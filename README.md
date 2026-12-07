# windows-cursor-creator

An agent skill ([SKILL.md](https://agentskills.io) format, installable with
[`npx skills add`](https://github.com/anthropics/skills)) that creates Windows mouse cursor sets.

[`cursor-creator`](skills/cursor-creator/SKILL.md) draws the 17 Windows cursor roles in three
forms and every icon style, writes `.cur` and animated `.ani` files plus an `install.inf`, checks
them with the Windows loader, and applies or restores the pointer scheme.

## Install

cursor-creator reuses the rendering engine and styles of
[`icon-creator`](https://github.com/devohmycode/windows-icon-creator): install both. `npx skills add`
puts them in the same skills folder, where cursor-creator finds icon-creator.

```
npx skills add devohmycode/windows-icon-creator
npx skills add devohmycode/windows-cursor-creator
```

## Requirements

Those of icon-creator: Windows 10 or 11, Python 3.10+ with Pillow, Microsoft Edge or Chrome,
PowerShell. Its `doctor.ps1` checks them.

## Related projects

| Repository | Skill |
|---|---|
| [`windows-icon-creator`](https://github.com/devohmycode/windows-icon-creator) | the icons, and the engine this skill needs |
| [`windows-wallpaper-creator`](https://github.com/devohmycode/windows-wallpaper-creator) | wallpapers and `.theme` files that use these cursors |

## Layout

```
skills/cursor-creator/   SKILL.md, scripts/, references/
tools/                   release checks (check_release.py, check_skills.py)
```

`python tools/check_skills.py --with <skills folder>` also checks the icon-creator scripts the
skill names, when icon-creator is installed in that folder.

## License

MIT (see [LICENSE](LICENSE)).
