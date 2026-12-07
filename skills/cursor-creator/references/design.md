# Cursor design

How the cursors are drawn (`roles.py`), dressed (`cursor_styles.py`) and judged. Read before
adding a look or changing a role.

## The grid

- 32 units = the 32 px cursor, the size a 100 % display shows. The art sits in the top-left of
  the canvas, as in Windows' own cursors (its arrow uses 12 × 19 px, tip at 0,0); the rest of
  the canvas stays transparent.
- Parts describe the inner shape; the style's outline grows outward by `line_w` with round
  joins. The arrow's inner tip is at 1,1, so its outlined tip lands on 0,0.
- Straight edges lie on whole units, 1-unit strokes on half units (crosshair, I-beam, finger
  lines): the 32 px image stays crisp. Diagonals are anti-aliased, as Windows' are.
- Outlines are drawn for all parts before any fill: overlapping parts (the fingers and palm of
  the hand) merge into one silhouette, and a gap smaller than two outlines closes (the head and
  shoulders of the person badge).
- Larger sizes are the same drawing scaled (48 px is 1.5 ×): outlines grow with them.

## Roles

| Role | Settings name | File | Hotspot (units) | Art (units) | Drawing |
|---|---|---|---|---|---|
| Arrow | Normal select | arrow.cur | 0, 0 | 13 × 20 | 45° arrow, tail at the lower right |
| Help | Help select | help.cur | 0, 0 | 24 × 24 | arrow and a "?" in the accent |
| AppStarting | Working in background | appstarting.ani | 0, 0 | 25 × 29 | arrow and a small spinner (an hourglass in `retro`) |
| Wait | Busy | wait.ani | 16, 16 | 20 × 20 | ring with a 120° accent arc (an hourglass in `retro`) |
| Crosshair | Precision select | crosshair.cur | 15.5, 15.5 | 23 × 23 | four 1-px lines, a 3 px gap around the hotspot |
| IBeam | Text select | ibeam.cur | 4.5, 12 | 9 × 22 | 1-px stem and serifs |
| NWPen | Handwriting | nwpen.cur | 0, 0 | 19 × 19 | pen, nib at the top left, accent cap |
| No | Unavailable | no.cur | 8.5, 8.5 | 17 × 17 | ring and slash |
| SizeNS | Vertical resize | sizens.cur | 4.5, 11.5 | 9 × 23 | double arrow |
| SizeWE | Horizontal resize | sizewe.cur | 11.5, 4.5 | 23 × 9 | double arrow |
| SizeNWSE | Diagonal resize 1 | sizenwse.cur | 8.5, 8.5 | 17 × 17 | double arrow ↖↘ |
| SizeNESW | Diagonal resize 2 | sizenesw.cur | 8.5, 8.5 | 17 × 17 | double arrow ↗↙ |
| SizeAll | Move | sizeall.cur | 11.5, 11.5 | 23 × 23 | four-headed cross |
| UpArrow | Alternate select | uparrow.cur | 4.5, 0 | 9 × 21 | upward arrow |
| Hand | Link select | hand.cur | 6, 0 | 19 × 24 | pointing hand, three finger lines |
| Pin | Location select | pin.cur | 6, 0 | 29 × 30 | hand and a map pin in the accent |
| Person | Person select | person.cur | 6, 0 | 30 × 30 | hand and a person in the accent |

The pixel of a hotspot at size n is `floor(x * n / 32)`; `build` warns when the hotspot pixel of
a pointing role is transparent. The busy ring and the crosshair keep a transparent center, as
Windows' do. The table is the classic form; the other forms keep the roles and the tips but
move some centers by half a unit (see below).

## Forms

A form is a family of silhouettes (`FORMS` in `roles.py`); a look dresses any form. All three
are our own drawings: popular third-party packs were only looked at to see that
users want other silhouettes than Windows' (their shapes are not copied).

| Role | `classic` | `rounded` | `modern` |
|---|---|---|---|
| Arrow, Help, AppStarting | arrow with a 2.5-unit tail | tail 3.4 units, round end; corners rounded 2 units | full tailless dart (11.4 × 15 inside the outline), softened tip, hotspot 1,1 |
| Spinner (AppStarting, Wait) | ring, 120° accent arc | thicker ring (3.9 units) | 3 dots (AppStarting) or 8 dots all around (Wait), shrinking behind the leading one |
| Crosshair | four 1-px lines, square ends | round ends | reticle: ring, four ticks, center dot |
| IBeam | straight serifs | round ends | curved serifs |
| No | ring and slash (2.4) | thicker (3.0) | filled disc with a slash in the outline color |
| SizeNS / SizeWE | double arrow, shaft 2, center 4.5,11.5 / 11.5,4.5 | shaft 3, heads 8 wide, center 5,11.5 / 11.5,5 | two heads apart and a center dot, center 5.5,11.5 / 11.5,5.5 |
| Diagonals, SizeAll | double and four-headed arrows | thicker | split heads around a dot (diagonals centered 9,9) |
| UpArrow | shaft 2, hotspot 4.5,0 | shaft 3, hotspot 5,0 | thin shaft, rounded head, hotspot 5.5,0.5 |
| Hand, Pin, Person | hand with finger lines; pin and person badges | same | smooth hand (index and one fist), hotspot 6.2,0.5; accent disc badge with the glyph in the body color |

The modern form also adds a soft shadow down and to the right (`MODERN_SHADOW`) when the look
has none, except in pixel art. `MODERN_LINE` can force a thicker outline; it is 1, after screen
captures of a Windows 11-style pack: its arrow is 13 × 17 px, outlined with
1 px of pure black around a pure white body (a file zoomed 8 times had suggested 1.5 px, which
looked thick and blurred on screen). `fluent` now draws exactly that, and the dart's left edge
lies on a whole unit so that its outline is one crisp black column. Compare such details on a
screen capture or a pixel map, not on a smoothed enlargement. Parts sit half a unit from the
canvas edges (No centered 9,9, IBeam 5,12, pen hotspot 1,1). Windows adds its own pointer shadow
when that setting is on: in use the shadow is then doubled, as with those
packs, while the preview of Mouse Properties shows only the one drawn in the cursor.

Corner rounding: `rounded_path` cuts each corner by up to `ROUND` (2 units; 1 hardly shows at
32 px) and joins with a quadratic curve; a point `(x, y, r)` sets its own radius, 0 for a sharp
tip (the arrow's hotspot). Dots of the modern spinners are spaced so that their outlines do not
merge (they read as a worm when they touch). Compare forms with `cursors.py forms --style …`.

## Looks

One look per icon style (26, the seven material styles of icon-creator's `styles_material.py` (papercut, enamel, chrome, holo, halftone, lowpoly, patch), `captiva` and `squircle` included); `python cursors.py styles` lists them. Fields of `Look`: `body` (color,
or a vertical `"v"` or diagonal `"d"` gradient over the role's art box), `line` and `line_w` (the
outline), `halo` and `halo_w` (an outer edge around the whole cursor), `accent` and
`accent_line` (badges, "?", spinner arc, sand), `detail`, `glow`, `shadow`, `gloss`, `pixel`,
`variant`, `tone` (light, dark or accent: names and accent use) and `spinner` (the ring's color).

Painting order: shadow, glow, halo, outline, body, gloss, accent marks (spinner arc, sand),
progress ring (rim, then color), accent parts with their outline, details.

**The rule**: a fill and an outline of opposite lightness, so one of them stands out on any
background. A light rim (glass, clear, sticker, vivid) needs a dark halo of 1 unit; a dark
outline on a dark body (neon) needs a light or glowing one.

Contrast of the classic arrow at 32 px: share of its pixels at 3:1 against white / a beige
wallpaper (#E2C4B0) / the dark theme (#191919), printed by `board` (accent #0078D4). `rounded` gives close figures; in `modern` the pale pixels of the soft shadow lower the
share on white by up to 16 points (obsidian 46 / 44 / 49 %), the cursor itself staying as visible:

| Look | White | Beige | Dark | Look | White | Beige | Dark |
|---|---|---|---|---|---|---|---|
| `obsidian` | 62 % | 49 % | 46 % | `sticker` | 47 % | 16 % | 89 % |
| `tinted` | 94 % | 47 % | 51 % | `vivid` | 54 % | 21 % | 83 % |
| `engraved` | 46 % | 31 % | 65 % | `retro` | 40 % | 40 % | 60 % |
| `flat` | 51 % | 49 % | 98 % | `brutalist` | 63 % | 54 % | 42 % |
| `glass` | 15 % | 14 % | 82 % | `duotone` | 42 % | 28 % | 68 % |
| `outline` | 41 % | 34 % | 59 % | `clear` | 15 % | 13 % | 83 % |
| `neon` | 60 % | 58 % | 41 % | `aqua` | 65 % | 41 % | 57 % |
| `fluent` | 45 % | 32 % | 67 % | `clay` | 42 % | 27 % | 68 % |
| | | | | `skeuo` | 42 % | 31 % | 67 % |

The seven material looks, measured the same way with the sky accent (#4CC2FF): `papercut`
64 / 46 / 51 %, `enamel` 73 / 39 / 76 % (a 1.2-unit bronze edge and a deeper body: with a 0.7
edge and a body at L 0.60 it fell to 12 % on beige), `chrome` 47 / 34 / 65 %, `holo`
37 / 28 / 68 %, `halftone` 97 / 52 / 46 %, `lowpoly` 95 / 47 / 51 %, `patch` 95 / 58 / 39 %.
In `modern` with the sky accent, `sticker` and `vivid` drop to 13 % on beige.

`glass` and `clear` stay weak on light backgrounds, as their icons do: the body is nearly white
or transparent and only the dark edge holds. Under 15 % on one background, rework a new look.
The most even on light and dark backgrounds: `obsidian`, `neon`, `brutalist`, `retro`, `flat`.

## Pixel art (`retro`)

Drawn at 4 times the size with `shape-rendering="crispEdges"`, sampled back (nearest pixel),
alpha set to 0 or 255, colors snapped to the look's palette (a grey edge pixel goes to the nearest
grey, not to the navy accent). 32 and 48 px are drawn; 64, 96 and 128 px enlarge the 32 px
image by 2, 3 and 4. The busy cursors become an hourglass whose sand runs over the loop.

## Animation

36 frames of 2 jiffies, 30 images a second and 1.2 s per loop (Windows' own: 18 frames of 3,
which looks jerky next to Windows 11-style packs), each frame 32 to 96 px (see formats.md for why
not 128). AppStarting keeps the arrow still and its hotspot on the tip; Wait has its hotspot in
the center.

- Classic and rounded: a ring track in the body color and a 120° accent arc turning 10° per
  frame, one full turn per loop.
- Modern: Windows 11's indeterminate progress ring, no track. `ring_arc(t)`: during the first
  half of the loop the head runs ahead while the tail creeps (the arc grows from 20° to 260°),
  then the tail catches up; head and tail both turn 360° per loop, so the last frame flows into
  the first. The arc takes the pure accent (`Look.spinner`, set by `looks()`) with a thin rim one
  shade darker (lighter for a dark color), plus the form's soft shadow. A tone of the look made
  it dull, and outlined dots crowded each other: the Windows 11-style ring reads better.

## Color variants and names

The accent paints the spinner, the "?", the badges and the pen cap, and the body of the looks
whose `tone` is `accent` (tinted, engraved, flat, sticker, vivid, duotone, aqua, clay). Looks
with a neutral body (`light`: fluent, glass, outline, retro, brutalist, clear, skeuo; `dark`:
obsidian, neon) take the pure accent for those parts, their outline giving the contrast; neon
keeps a bright tone of it, being drawn in the accent. Named accents are in `ACCENTS`
(`cursor_styles.py`): Windows' blue, then a nine-color palette
(sky blue #4CC2FF, neon pink #FF2E97, gold #D9A521, mauve #B47EDB, sky green #45D483, orange
#FF8A1F, cyan #22D3EE, navy #1F3F99, black #141414), sky blue being the main accent of every
set, and every set existing in the 8 other colors too; a color of one's
own is `name=#RRGGBB`. The palette sheet `_source/cursors/palette-proposal.png`
shows them on the ring, the "?" and the badge, in a light and a dark look, on both backgrounds. Black and
navy hardly show on the dark theme in light looks: only the outline and the rim carry them.

Windows shows the set under the name `scheme_name` gives it: style, form, then `Light` or
`Dark` (the body's tone) and the variant when it is not the main accent, or the color for an
accent body: "Fluent Modern Light", "Fluent Modern Light Sky", "Flat Modern Neon Pink". The
user asked for no prefix (a first version started with the folder's name).

## Changing things

- **A new look**: add it to `looks()` (with a short `note`), build it, read its sheet (both
  backgrounds, every size, hotspots in red) and the board, check the contrast, run `verify`.
  A look named after an icon style is built for that style's folder.
- **A role**: edit its drawing in `roles.py` (in `_classic` for classic and rounded, in
  `_modern`), keep its hotspot point, rebuild every look (the drawing is shared), read the sheets
  of a dark, a light and the pixel-art look.
- **A form**: add it to `FORMS` with a note and a drawing function for its roles, then run
  `forms` to compare it with the others before building it for every look.
- **The accent**: `build --accent "#RRGGBB"`; badges and spinners follow, each look derives its
  own tones from it in OKLCH.
