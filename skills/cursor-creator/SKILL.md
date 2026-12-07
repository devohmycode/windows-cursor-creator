---
name: cursor-creator
description: >-
  Creates Windows mouse cursor sets (.cur, animated .ani; 17 roles, 32-128 px) in the styles of
  the icon series, checks them with the Windows loader, applies or restores the pointer scheme.
  Use when the user asks for a cursor (curseur), a mouse pointer or a pointer scheme.
---

# Windows cursor creator

A cursor must be found at a glance on any background: a fill and an outline of opposite
lightness, a single-pixel hotspot where the user expects it, a crisp 32 px image (what a 100 %
display shows) and larger images for higher display scales. This skill draws the 17 Windows
roles on a 32-unit grid in three forms (families of silhouettes), dresses them in each style of
the icon series (`icon-creator`) and in color variants, writes `.cur` and `.ani` files and an
`install.inf`, checks them with the Windows loader, and applies them as a pointer scheme that
can be restored.

- **Forms**: `classic` (Windows' silhouettes, thin), `rounded` (the same roles softer and
  thicker: wide tail with a round end, thick shafts), `modern` (tailless dart, resize heads split
  around a dot, reticle, a Windows 11-like progress ring for busy, disc badges, a soft shadow;
  in `fluent`, a 13 × 17 px dart with a 1 px pure black outline and a pure white body, drawn
  like Windows 11-style packs). Any form goes with any look.
- **Color variants**: the accent (spinner, "?", badges, and the body of the looks that take it)
  is a name of `ACCENTS` (blue, sky, neon-pink, gold, mauve, sky-green, orange, cyan, navy,
  black) or a color of one's own written `name=#RRGGBB`. The main accent (sky blue by default,
  changed with `build --accent`; Windows' blue is the `blue` variant) fills `<form>/`; another variant fills
  `<form>-<variant>/`. Every set offers the 8 other colors of the palette (`cursors.variants`):
  27 styles × 3 forms × 9 colors = 729 sets, about 4.9 GB, about 4 h to build them all (`build` renders 8
  sets at a time, `verify` decodes 12 at a time, so that neither memory nor temporary files grow).
- **Names** (what Windows shows): style, form, then `Light` or `Dark` for a neutral body, plus
  the variant when it is not the main accent ("Fluent Modern Light", "Fluent Modern Light Sky",
  "Obsidian Classic Dark"); a body that takes the accent ends with the color ("Flat Modern Blue").
  Never a prefix such as the folder's name.

## What lives where

```
<icons root>/                               ← icons folder (icon-creator's root): run the commands from here
├── <style>/cursors/<form>[-<variant>]/     ← one set: <role>.cur|.ani (role = registry value name
│                                             in lower case: arrow.cur … wait.ani) and install.inf
├── _source/
│   ├── series.json                         ← styles of the series; "cursors": {"accent": "sky",
│   │                                         "variants": [the 8 other colors], "forms": [the 3 forms]}
│   ├── cursor_assignments.json             ← written by apply: the scheme to restore
│   └── cursors/                            ← forms-<style>.png; <set folder>/board.png, <style>.png
└── <skills folder>/cursor-creator/
    ├── scripts/   cursors.py (commands, sets, names, install.inf), roles.py (the 17 drawings per
    │              form), cursor_styles.py (looks, accents, painter), cursor_files.py (.cur/.ani
    │              writer and reader), verify_cursors.ps1, apply_cursors.ps1
    └── references/ formats.md (file formats, Windows facts), design.md (roles, forms, looks, rules)
```

The skill imports `icon-creator/scripts/engine.py` (Edge rendering at 4× supersampling, OKLCH
colors, contrast measure, BMP blocks): both skills must stay side by side in the same skills
folder. icon-creator comes from its own repository: `npx skills add devohmycode/windows-icon-creator`.

## Commands

With `C=<skills folder>/cursor-creator/scripts`, from the icons root (or with `--root <folder>`;
without either, the root is found as icon-creator's `paths.py` does):

| Goal | Command |
|---|---|
| Build every style, form and variant of the series | `python $C/cursors.py build` (729 sets, ~4 h; ~20 s a set) |
| Build some of them | `python $C/cursors.py build --style fluent --form modern --variant sky` (`all`: every one) |
| Change the main accent | `python $C/cursors.py build --accent blue` (a name or `#RRGGBB`, saved in series.json) |
| Resume an interrupted build (only the sets not complete) | `python $C/cursors.py build --missing` (a drawing changed since: rebuild those sets in full) |
| The whole palette for one set | `python $C/cursors.py build --style fluent --form modern --variant all` |
| A color of one's own | `python $C/cursors.py build --style fluent --form modern --variant "corail=#FF7F50"` |
| Compare the forms of a look (writes no cursor) | `python $C/cursors.py forms --style obsidian` → `_source/cursors/forms-obsidian.png` |
| Control sheet of a set: sizes, hotspot (red box), frames | `python $C/cursors.py sheet fluent --form modern --variant sky` → `_source/cursors/modern-sky/fluent.png` |
| Every style side by side, contrast of each arrow | `python $C/cursors.py board --form modern` → `_source/cursors/modern/board.png` |
| Check with Windows (pixels, hotspot, frames, timing) | `python $C/cursors.py verify --form all` (every color of the series unless `--variant` is given) |
| Write install.inf in built sets (build writes it too) | `python $C/cursors.py inf --style all --form all` |
| Describe cursor files (also Windows' own) | `python $C/cursors.py inspect C:\Windows\Cursors\aero_busy.ani` |
| List the looks, forms and variants | `python $C/cursors.py styles` |
| Current pointer scheme | `powershell -File $C/apply_cursors.ps1 status` |
| What applying would change | `powershell -File $C/apply_cursors.ps1 plan -Style fluent -Form modern -Variant sky` |
| Apply a set (on request only) | `powershell -File $C/apply_cursors.ps1 apply -Style fluent -Form modern` |
| Restore the previous scheme | `powershell -File $C/apply_cursors.ps1 restore` |

## Workflow

1. Read `_source/series.json` (styles, `cursors`). A new look, form or retouched role: read
   `references/design.md` first; a question on the files or on Windows: `references/formats.md`.
2. Build, then look at the sheet of each set touched and at the board, on the reference
   backgrounds: white, a light warm wallpaper (beige) and File Explorer's dark theme. `forms` compares the forms
   of a look without building them. Compare animations frame by frame (the sheet shows every
   other frame).
3. Run `verify`: it must report that Windows reads every size, hotspot and frame exactly.
4. Apply only when the user asks for it and names the set (style, form, variant). Run `plan`
   first and say what will change; `apply` records the previous scheme, `restore` brings it back.
   Do not move the folder of a set applied this way: the registry points to its files. A set
   installed with its `install.inf` is a copy in `C:\Windows\Cursors\<name>`: after a rebuild,
   install it again to update it.
5. Report what was built, the checks, and what the user should look at (the sheet).

## Rules that matter

- **Hotspot**: a point on the 32-unit grid (`roles.py`), its pixel at size n is
  `floor(x * n / 32)`. Tips at the top left (arrow 0,0; hand 6,0), centers for the busy ring,
  the crosshair and the resize arrows. Windows reads it per size from the file.
- **Contrast**: every look keeps a fill and an outline of opposite lightness; light-rimmed
  looks (glass, clear, sticker, vivid) add a dark edge. `board` prints the share of each arrow
  at 3:1 on white, beige and dark: under 15 % on one background, rework the look.
- **Sizes**: 32, 48, 64, 96, 128 px, as Windows' own cursors (the display-scale steps 100 to
  400 %). Pixel-art looks are drawn at 32 and 48 px and enlarged by whole factors.
- **Animation**: 36 frames of 2 jiffies (30 images a second, 1.2 s per loop), smoother than
  Windows' own 18 frames of 3. Frames hold 32 to 96 px in BMP: LoadImage refuses a bigger frame
  and does not decode PNG frames exactly (Windows enlarges the 96 px frame at 400 %); the number
  of frames is free (60 frames, 4 MB, load). The modern ring has no track and takes the pure
  accent with a thin rim: a flat or dark-outlined spinner looks dull next to Windows 11's.
- **Two ways to install**: `apply_cursors.ps1` (this user only, no administrator rights, takes
  effect at once, `restore` brings the previous scheme back; the files stay in the icons folder)
  or the set's `install.inf` (right-click > Install, administrator rights: copies the set to
  `C:\Windows\Cursors\<name>`, registers it and makes it current, then opens Mouse Properties
  on the Pointers tab with it selected: OK applies it; going back means choosing the previous
  scheme there, where Delete also removes a scheme from the list).

## Pitfalls

- PowerShell variable names ignore case: a local `$roles` hides a script `$Roles`. And
  `Get-Content` of a one-line file returns a string, not an array: wrap it in `@()`.
- A scheme string lists the 17 paths in the order of `ROLES`; Pin comes before Person. Third-party
  packs often swap them.
- `.theme` files shipped with Windows set 15 roles, not Pin and Person: a theme that bundles the
  cursors still needs `apply_cursors.ps1` (or the registry) for those two.
- The render of a pixel-art look is snapped to its colors: a grey edge pixel goes to the nearest
  grey, never to the accent.
- Dots of a spinner drawn with an outline merge into a worm when they come closer than two
  outlines; the progress ring avoids the problem.
- A full build lasts hours: run it in the background with `python -u` and a line-buffered log,
  and resume with `--missing` if the session ends (its background commands may be stopped).
