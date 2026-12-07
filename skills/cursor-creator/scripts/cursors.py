"""Cursor sets for Windows, one per icon style, form and color variant: 17 roles, .cur and .ani
files from 32 to 128 px, and the install.inf of each set.

The icons folder (the one holding _source/series.json) is --root, else the one icon-creator's
paths.py finds (ICON_CREATOR_ROOT, the current folder or its Icons/ sub-folder, <Pictures>/Icons):
  python cursors.py build [--style obsidian,retro] [--form modern] [--variant sky] [--accent blue]
  python cursors.py forms [--style obsidian]       → _source/cursors/forms-obsidian.png
  python cursors.py sheet obsidian [--form …] [--variant …] → _source/cursors/<set folder>/obsidian.png
  python cursors.py board [--style …] [--form …] [--variant …] → _source/cursors/<set folder>/board.png
  python cursors.py verify [--style …] [--form …] [--variant …] → Windows decodes every size and frame?
  python cursors.py inf [--style …] [--form …] [--variant …] → install.inf in built sets
  python cursors.py inspect file.cur …             → sizes, hotspots, formats, frames, timing
  python cursors.py styles                         → looks, forms and color variants
Output: <style>/cursors/<form>/ for the main accent, <style>/cursors/<form>-<variant>/ for the
others; <role>.cur|.ani (role = registry value name in lower case) and install.inf.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ICON_SCRIPTS = HERE.parents[1] / "icon-creator" / "scripts"
if not (ICON_SCRIPTS / "engine.py").is_file():
    sys.exit("cursor-creator needs the icon-creator skill installed beside it "
             "(npx skills add devohmycode/windows-icon-creator).")
sys.path.insert(0, str(ICON_SCRIPTS))
from cursor_files import cur_bytes, describe, read_cursor, write_ani, write_cur  # noqa: E402
from cursor_styles import ACCENTS, Look, looks, palette, svg  # noqa: E402
import paths  # noqa: E402
from engine import contrast_share, render  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from roles import ANIMATED, FORMS, FRAMES, JIFFIES, ROLES, draw, file_name, hotspot_pixel  # noqa: E402

SIZES = (32, 48, 64, 96, 128)       # Windows' own cursors: the display-scale steps 100 to 400 %
PIXEL_NATIVE = (32, 48)             # pixel art: drawn at these, the others enlarged from 32
# .ani frames stop at 96 px: LoadImage refuses a frame of 32-128 px in BMP (136 KB), and decodes
# PNG entries with differences; above 96 px Windows enlarges the 96 px frame (its own stop at 64).
ANI_SIZES = (32, 48, 64, 96)
SOLID_HOTSPOT = ("Arrow", "Help", "AppStarting", "NWPen", "UpArrow", "Hand", "Pin", "Person")
CHUNK = 8               # sets rendered together (memory: about 100 MB of images)
VERIFY_CHUNK = 12       # sets decoded together (temporary files: about 160 MB)
BACKGROUNDS = {"white": (255, 255, 255), "beige": (226, 196, 176), "dark": (25, 25, 25)}


# ── series and sets ────────────────────────────────────────────────────────

def load_series(root: Path) -> dict:
    f = root / "_source" / "series.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def save_series(root: Path, series: dict) -> None:
    f = root / "_source" / "series.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(series, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def chosen(option: str | None, default: list, known, kind: str) -> list:
    names = (list(known) if option == "all" else [s.strip() for s in option.split(",")]) if option else default
    unknown = [s for s in names if s not in known]
    if unknown:
        sys.exit(f"Unknown {kind}(s): {', '.join(unknown)}. Choose among: {', '.join(known)}")
    return names


def series_styles(series: dict, option: str | None) -> list:
    return chosen(option, series.get("styles") or [series.get("style", "fluent")], looks(), "style")


def series_forms(series: dict, option: str | None) -> list:
    return chosen(option, series.get("cursors", {}).get("forms", ["classic"]), FORMS, "form")


HEX = re.compile(r"#[0-9A-Fa-f]{6}")


def parse_variant(text: str) -> tuple:
    """(name, color) of a color variant: a name of ACCENTS, or name=#RRGGBB for a color of
    one's own (name in lower case, words joined by hyphens: corail=#FF7F50)."""
    text = text.strip()
    if text in ACCENTS:
        return text, ACCENTS[text]
    if "=" in text:
        name, color = (s.strip() for s in text.split("=", 1))
        if re.fullmatch(r"[a-z][a-z0-9-]*", name) and HEX.fullmatch(color):
            return name, color.upper()
    sys.exit(f"Unknown variant {text}: a name ({', '.join(ACCENTS)}) or name=#RRGGBB")


def main_accent(series: dict) -> tuple:
    """(name, color) of the series' main accent: a variant (default sky) or a bare #RRGGBB."""
    value = series.get("cursors", {}).get("accent", "sky")
    return ("custom", value.upper()) if HEX.fullmatch(value) else parse_variant(value)


def series_variants(series: dict, option: str | None) -> list:
    """[(name, color)] to make: the main accent and cursors.variants, or exactly the option's
    list (names, name=#RRGGBB, or all for every name of ACCENTS)."""
    main = main_accent(series)
    if option:
        texts = list(ACCENTS) if option == "all" else [t for t in option.split(",") if t.strip()]
        return [main if t.strip() == main[0] else parse_variant(t) for t in texts]
    return [main] + [parse_variant(t) for t in series.get("cursors", {}).get("variants", []) if t != main[0]]


def words(name: str) -> str:
    return " ".join(w.capitalize() for w in name.split("-"))


@dataclass
class CursorSet:
    style: str
    form: str
    variant: str        # accent name
    accent: str         # its color
    look: Look
    folder: Path
    scheme: str         # the name Windows shows in Mouse Properties


def scheme_name(style: str, form: str, variant: str, look: Look, main: str) -> str:
    """"Fluent Modern Light": style, form, then Light or Dark for a neutral body (plus the color
    of a variant other than the main accent), or the color for a body that takes the accent."""
    parts = [style.capitalize(), form.capitalize()]
    if look.tone == "accent":
        parts.append(words(variant))
    else:
        parts.append(look.tone.capitalize())
        if variant != main:
            parts.append(words(variant))
    return " ".join(parts)


def make_sets(root: Path, series: dict, styles: list, forms: list, variants: list) -> list:
    """variants: [(name, color)]; the main accent's sets go to <form>/, the others to <form>-<name>/."""
    main = main_accent(series)[0]
    out = []
    for variant, accent in variants:
        table = looks(accent)
        for style in styles:
            for form in forms:
                folder = root / style / "cursors" / (form if variant == main else f"{form}-{variant}")
                out.append(CursorSet(style, form, variant, accent, table[style], folder,
                                     scheme_name(style, form, variant, table[style], main)))
    return out


# ── install.inf ────────────────────────────────────────────────────────────

def inf_text(scheme: str) -> str:
    """The install.inf of a set, in the usual layout of cursor packs: right-click > Install copies
    the files to C:\\Windows\\Cursors\\<scheme> (administrator rights), registers the scheme
    (17 paths in the order of ROLES), writes it as the current one, and leaves in
    RunOnce\\Setup the command that opens Mouse Properties on the Pointers tab once the install is
    over: the scheme shows there selected, OK applies it."""
    files = [file_name(r) for r in ROLES]
    target = "%10%\\%CUR_DIR%\\"
    lines = [
        f'; Cursor scheme "{scheme}". Right-click > Install (administrator rights): Mouse Properties',
        "; then opens on the Pointers tab with the scheme selected; press OK to apply it.",
        "",
        "[Version]",
        'signature="$CHICAGO$"',
        "",
        "[DefaultInstall]",
        "CopyFiles = Scheme.Cur",
        "AddReg    = Scheme.Reg, Scheme.Current",
        "",
        "[DestinationDirs]",
        'Scheme.Cur = 10,"%CUR_DIR%"',
        "",
        "[Scheme.Reg]",
        'HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%",0x00020000,"'
        + ",".join(target + f for f in files) + '"',
        "",
        "[Scheme.Current]",
        'HKCU,"Control Panel\\Cursors",,0x00020000,"%SCHEME_NAME%"',
        'HKCU,"Control Panel\\Cursors","Scheme Source",0x00010001,1',
        *[f'HKCU,"Control Panel\\Cursors",{r},0x00020000,"{target}{file_name(r)}"' for r in ROLES],
        "; run once the install is over: Mouse Properties (main.cpl), tab 1 = Pointers",
        'HKLM,"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\RunOnce\\Setup","%SCHEME_NAME%",,'
        '"rundll32.exe shell32.dll,Control_RunDLL main.cpl @0,1"',
        "",
        "[Scheme.Cur]",
        *files,
        "",
        "[Strings]",
        f'CUR_DIR     = "Cursors\\{scheme}"',
        f'SCHEME_NAME = "{scheme}"',
    ]
    return "\r\n".join(lines) + "\r\n"


def write_inf(cs: CursorSet) -> None:
    (cs.folder / "install.inf").write_bytes(inf_text(cs.scheme).encode("ascii"))


# ── rendering ──────────────────────────────────────────────────────────────

def snap(im: Image.Image, colors: list) -> Image.Image:
    """Pixel art: alpha to 0 or 255, each opaque pixel to the nearest color of the look; a grey
    pixel (a blend of the fill and the outline) goes to the nearest grey of the look, never to a
    colored one (mid grey is nearer navy than black or white)."""
    rgb = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in colors]
    greys = [c for c in rgb if max(c) - min(c) < 24] or rgb
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    src, dst = im.load(), out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = src[x, y]
            if a >= 128:
                pool = greys if max(r, g, b) - min(r, g, b) < 24 else rgb
                dst[x, y] = min(pool, key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2) + (255,)
    return out


def render_drawings(jobs: list, sizes=SIZES) -> dict:
    """jobs: [(key, look, drawing)] → {key: {size: RGBA image}}. A pixel-art look is drawn 4 times
    larger and sampled (whole pixels, no blend) at 32 and 48 px, then enlarged from 32 px."""
    items = []
    for key, look, d in jobs:
        if look.pixel:
            items += [((key, n), 4 * n, svg(d, look, 4 * n)) for n in PIXEL_NATIVE]
        else:
            items += [((key, n), n, svg(d, look, n)) for n in sizes]
    images = render(items)
    out = {}
    for key, look, d in jobs:
        imgs = {}
        for n in sizes:
            if look.pixel:
                m = n if n in PIXEL_NATIVE else 32
                base = snap(images[(key, m)].resize((m, m), Image.Resampling.NEAREST), palette(look))
                imgs[n] = base if n == m else base.resize((n, n), Image.Resampling.NEAREST)
            else:
                imgs[n] = images[(key, n)]
        out[key] = imgs
    return out


def build(sets: list) -> None:
    """Builds the sets CHUNK at a time: a set's images take about 12 MB in memory, and a whole
    series with its color variants (459 sets) would not fit."""
    for start in range(0, len(sets), CHUNK):
        print(f"Sets {start + 1}-{min(start + CHUNK, len(sets))} of {len(sets)}", flush=True)
        _build_chunk(sets[start:start + CHUNK])


def _build_chunk(sets: list) -> None:
    jobs, drawings = [], {}
    for i, cs in enumerate(sets):
        for role in ROLES:
            for frame in (range(FRAMES) if role in ANIMATED else [None]):
                d = draw(role, frame, cs.look.variant, cs.form)
                drawings[(i, role, frame)] = d
                jobs.append(((i, role, frame), cs.look, d))
    images = render_drawings(jobs)
    for i, cs in enumerate(sets):
        cs.folder.mkdir(parents=True, exist_ok=True)
        warnings = []
        for role in ROLES:
            frames = []
            for frame in (range(FRAMES) if role in ANIMATED else [None]):
                d, imgs = drawings[(i, role, frame)], images[(i, role, frame)]
                hots = {n: hotspot_pixel(d, n) for n in SIZES}
                if role in SOLID_HOTSPOT and frame in (None, 0) and imgs[32].getpixel(hots[32])[3] == 0:
                    warnings.append(f"{role}: transparent hotspot pixel {hots[32]} at 32 px")
                frames.append((imgs, hots))
            path = cs.folder / file_name(role)
            if role in ANIMATED:
                write_ani(path, [cur_bytes({n: im[n] for n in ANI_SIZES}, {n: h[n] for n in ANI_SIZES})
                                 for im, h in frames], JIFFIES, title=f"{cs.scheme} {role}")
            else:
                write_cur(path, *frames[0])
        write_inf(cs)
        print(f'"{cs.scheme}": {len(ROLES)} cursors and install.inf in {cs.folder}'
              + "".join(f"\n  warning: {w}" for w in warnings))


# ── sheets ─────────────────────────────────────────────────────────────────

def _font(size: int = 12):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def frames_of(path: Path) -> tuple:
    """[{size: image}] per frame (one frame for a .cur), and [{size: hotspot}] alongside."""
    c = read_cursor(path)
    groups = c["frames"] if c["kind"] == "ani" else [c["entries"]]
    return ([{e["size"]: e["image"] for e in g} for g in groups],
            [{e["size"]: e["hotspot"] for e in g} for g in groups])


def grid(rows: list, out: Path, zoom: int = 2) -> None:
    """rows: [(label, [32 px image per role])] on a light warm wallpaper (beige) and on the dark theme."""
    cell, label, gap = 32 * zoom + 8, 150, 16
    half = len(ROLES) * cell + gap
    sheet = Image.new("RGB", (label + 2 * half, 34 + len(rows) * cell), "#FFFFFF")
    dr = ImageDraw.Draw(sheet)
    for b, bg in enumerate(("#E2C4B0", "#191919")):
        x0 = label + b * half
        dr.rectangle([x0, 0, x0 + len(ROLES) * cell, sheet.height], fill=bg)
        for i, role in enumerate(ROLES):
            dr.text((x0 + i * cell + 4, 8), role[:9], fill="#5A4A40" if b == 0 else "#A0A0A0", font=_font(11))
    for r, (name, ims) in enumerate(rows):
        y = 34 + r * cell
        dr.text((8, y + cell // 2 - 8), name, fill="#333333", font=_font(13))
        for i, im in enumerate(ims):
            big = im.resize((32 * zoom, 32 * zoom), Image.Resampling.NEAREST)
            for b in range(2):
                sheet.paste(big, (label + b * half + i * cell + 4, y + 4), big)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(out)


def board(root: Path, sets: list) -> None:
    """Every role of the given sets (one form and variant) at 32 px, read back from the files;
    prints the contrast of each set's arrow."""
    rows = []
    print("| Set | white | beige | dark |\n|---|---|---|---|")
    for cs in sets:
        ims = [frames_of(cs.folder / file_name(r))[0][0][32] for r in ROLES]
        print(f"| {cs.scheme} | " + " | ".join(f"{contrast_share(ims[0], bg):.0%}" for bg in BACKGROUNDS.values()) + " |")
        rows.append((cs.scheme, ims))
    grid(rows, root / "_source" / "cursors" / sets[0].folder.name / "board.png")


def forms_sheet(root: Path, styles: list, accent: str) -> None:
    """Every form of the given looks at 32 px, rendered directly into one preview image,
    _source/cursors/forms-<styles>.png (no cursor file written)."""
    all_looks = looks(accent)
    jobs = [((style, form, role), all_looks[style], draw(role, 0 if role in ANIMATED else None,
                                                          all_looks[style].variant, form))
            for style in styles for form in FORMS for role in ROLES]
    images = render_drawings(jobs, sizes=(32,))
    rows = [(f"{style} {form}" if len(styles) > 1 else form,
             [images[(style, form, role)][32] for role in ROLES]) for style in styles for form in FORMS]
    grid(rows, root / "_source" / "cursors" / f"forms-{'-'.join(styles) if len(styles) < 4 else 'all'}.png")


def style_sheet(root: Path, cs: CursorSet) -> None:
    """One set: each role at 32 px (three times larger, hotspot boxed in red) then 48 to 128 px,
    on beige and on dark; every other frame of the animated roles below."""
    zoom = 3
    row_h, label = max(32 * zoom, SIZES[-1]) + 12, 96
    half = 32 * zoom + sum(SIZES[1:]) + 12 * len(SIZES) + 8
    anim_h = 2 * 2 * (32 * 2 + 12)
    sheet = Image.new("RGB", (label + 2 * half, len(ROLES) * row_h + anim_h + 16), "#FFFFFF")
    dr = ImageDraw.Draw(sheet)
    for b, bg in enumerate(("#E2C4B0", "#191919")):
        dr.rectangle([label + b * half, 0, label + (b + 1) * half - 8, sheet.height], fill=bg)
    for r, role in enumerate(ROLES):
        y = r * row_h + 6
        dr.text((8, y + row_h // 2 - 10), role, fill="#333333", font=_font(13))
        frames, hots = frames_of(cs.folder / file_name(role))
        for b in range(2):
            x = label + b * half + 6
            big = frames[0][32].resize((32 * zoom, 32 * zoom), Image.Resampling.NEAREST)
            sheet.paste(big, (x, y), big)
            hx, hy = hots[0][32]
            dr.rectangle([x + hx * zoom, y + hy * zoom, x + hx * zoom + zoom - 1, y + hy * zoom + zoom - 1], outline="#FF2020")
            x += 32 * zoom + 12
            for n in SIZES[1:]:
                im = frames[0].get(n)       # .ani frames stop at 96 px
                if im:
                    sheet.paste(im, (x, y + (row_h - 12 - n) // 2 if n < row_h - 12 else y), im)
                x += n + 12
    y = len(ROLES) * row_h + 10
    for role in ANIMATED:
        frames, _ = frames_of(cs.folder / file_name(role))
        shown = frames[::2]
        for line in (shown[:len(shown) // 2], shown[len(shown) // 2:]):
            for b in range(2):
                x = label + b * half + 6
                for fr in line[:len(line) // 2] if b == 0 else line[len(line) // 2:]:
                    im = fr[32].resize((64, 64), Image.Resampling.NEAREST)
                    sheet.paste(im, (x, y), im)
                    x += 64 + 8
            dr.text((8, y + 24), role, fill="#333333", font=_font(13))
            y += 64 + 12
    out = root / "_source" / "cursors" / cs.folder.name / f"{cs.style}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(out)


# ── verification ───────────────────────────────────────────────────────────

def verify(sets: list) -> bool:
    """Decodes every cursor with Windows (verify_cursors.ps1) and compares each size and frame,
    pixel for pixel, and each hotspot, with what the file holds; VERIFY_CHUNK sets at a time, the
    decoded frames of a set taking about 13 MB of temporary files."""
    files = [cs.folder / file_name(r) for cs in sets for r in ROLES]
    missing = [str(p) for p in files if not p.exists()]
    if missing:
        sys.exit("Missing (build first): " + ", ".join(missing[:5]))
    problems = []
    step = VERIFY_CHUNK * len(ROLES)
    for start in range(0, len(files), step):
        problems += _verify_files(files[start:start + step])
    for p in problems[:20]:
        print(p)
    if not problems:
        print(f"Windows reads every size, hotspot and frame exactly ({len(files)} cursors, {len(sets)} set(s)).")
    return not problems


def _verify_files(files: list) -> list:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        lst = Path(tmp, "list.txt")
        lst.write_text("\n".join(str(p.resolve()) for p in files), encoding="utf-8")
        run = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                              str(HERE / "verify_cursors.ps1"), "-List", str(lst), "-OutDir", tmp,
                              "-Sizes", ",".join(map(str, SIZES))], capture_output=True, text=True)
        if run.returncode:
            sys.exit(run.stderr or run.stdout)
        decoded = {}
        for ln in run.stdout.strip().splitlines():
            i, n, w, h, hx, hy, steps, jif = map(int, ln.split())
            decoded[(i, n)] = (w, h, hx, hy, steps, jif)
        for i, path in enumerate(files):
            c = read_cursor(path)
            frames, hots = frames_of(path)
            for n in SIZES:
                w, h, hx, hy, steps, jif = decoded[(i, n)]
                where = f"{path.parent.parent.parent.name}/{path.parent.name}/{path.name} {n} px"
                if (w, h) != (n, n):
                    problems.append(f"{where}: Windows reads {w}x{h}")
                if n not in frames[0]:      # a size the file does not hold: Windows enlarges the largest
                    continue
                if (hx, hy) != hots[0][n]:
                    problems.append(f"{where}: Windows reads the hotspot {hx},{hy}, the file has {hots[0][n]}")
                want_steps = len(frames) if c["kind"] == "ani" else 1
                if steps != want_steps or (c["kind"] == "ani" and jif != c["jiffies"]):
                    problems.append(f"{where}: Windows reads {steps} steps at {jif} jiffies")
                for k in range(min(steps, len(frames))):
                    raw = Path(tmp, str(i), f"{n}-{k}.raw").read_bytes()
                    got = Image.frombytes("RGBA", (w, h), raw, "raw", "BGRA")
                    if got.tobytes() != frames[k][n].tobytes():
                        problems.append(f"{where} frame {k}: pixels differ")
                        break
    return problems


# ── command line ───────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="icons folder (default: see icon-creator's paths.py)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def selection(p, style=True):
        if style:
            p.add_argument("--style", help="comma-separated styles, or all (default: the series' styles)")
        p.add_argument("--form", help="comma-separated forms, or all (default: cursors.forms of the series)")
        p.add_argument("--variant", help="comma-separated color variants, or all "
                                         "(default: the main accent and cursors.variants)")

    b = sub.add_parser("build", help="build the cursor sets and their install.inf")
    selection(b)
    b.add_argument("--accent", help="main accent of the series: a name or #RRGGBB, saved in series.json")
    b.add_argument("--missing", action="store_true",
                   help="only the sets not complete yet (resumes an interrupted build)")
    fo = sub.add_parser("forms", help="compare the forms of some looks: writes _source/cursors/forms-<styles>.png, no cursor")
    fo.add_argument("--style", help="looks to show (default: the series' main style)")
    s = sub.add_parser("sheet", help="control sheet of one set")
    s.add_argument("style")
    selection(s, style=False)
    bo = sub.add_parser("board", help="every style side by side, for one form and variant")
    selection(bo)
    v = sub.add_parser("verify", help="decode with Windows and compare")
    selection(v)
    n = sub.add_parser("inf", help="write install.inf in built sets (build writes it too)")
    selection(n)
    i = sub.add_parser("inspect", help="describe .cur/.ani files")
    i.add_argument("files", nargs="+")
    sub.add_parser("styles", help="list the looks, forms and color variants")
    a = ap.parse_args()

    root = paths.set_root(paths.resolve_root(a.root))
    series = load_series(root)
    if a.cmd == "styles":
        for name, look in looks().items():
            print(f"look     {name:10} {look.tone:6} {look.note}")
        for name, note in FORMS.items():
            print(f"form     {name:10} {note}")
        print("variants " + ", ".join(f"{k} {v}" for k, v in ACCENTS.items()) + f" (main: {main_accent(series)[0]})")
        return
    if a.cmd == "inspect":
        for p in a.files:
            print(describe(Path(p)))
        return
    if a.cmd == "build" and a.accent:
        series.setdefault("cursors", {})["accent"] = a.accent.upper() if HEX.fullmatch(a.accent) else a.accent
        main_accent(series)                      # validates it
        save_series(root, series)
    if a.cmd == "forms":
        forms_sheet(root, chosen(a.style, [series.get("style", "fluent")], looks(), "style"), main_accent(series)[1])
        return
    styles = chosen(a.style, [], looks(), "style") if a.cmd == "sheet" else series_styles(series, a.style)
    forms, variants = series_forms(series, a.form), series_variants(series, a.variant)
    sets = make_sets(root, series, styles, forms, variants)
    if a.cmd == "build":
        if a.missing:      # install.inf is written last: a set without it, or without a cursor, is incomplete
            names = [file_name(r) for r in ROLES] + ["install.inf"]
            sets = [cs for cs in sets if not all((cs.folder / n).exists() for n in names)]
            print(f"{len(sets)} set(s) not complete yet")
        build(sets)
    elif a.cmd == "sheet":
        style_sheet(root, sets[0])
    elif a.cmd == "board":
        board(root, [cs for cs in sets if cs.form == forms[0] and cs.variant == variants[0][0]])
    elif a.cmd == "verify":
        sys.exit(0 if verify(sets) else 1)
    elif a.cmd == "inf":
        done = 0
        for cs in sets:
            if all((cs.folder / file_name(r)).exists() for r in ROLES):
                write_inf(cs)
                done += 1
            else:
                print(f"skipped {cs.folder}: not built")
        print(f"install.inf written in {done} set(s).")


if __name__ == "__main__":
    main()
