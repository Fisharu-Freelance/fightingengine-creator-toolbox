# CT-011 finished theme acceptance

Copy this checklist into a private review folder outside `ui/NAME`. The checker
rejects extra files in the theme source. Keep assets and rights evidence local.
Record NAME, source revision, engine version, date and reviewer. Leave untested
items open. See [UI customisation](../ui_customisation.md) for setup.

## Inventory before building

- [ ] Compare the source folder with its generated `FILES.md`. Record each
  replacement below, one row per file, including optional banners and sounds.
  For inherited files record the Default version, source path and applicable
  licence or notice. List deliberate defaults for each area under review.
- [ ] Verify each licence permits the intended edits and distribution in the
  exported pack, including font redistribution. Save the terms or permission
  and required credit text. Resolve missing or ambiguous rights before sharing.
- [ ] Match `theme.ini` name, author and licence to the inventory. Check the
  built `screenpack.json`, `LICENSE.txt` and `NOTICE.txt` and account for any
  additional credits in the distribution. A theme-wide label alone cannot
  establish individual rights.

| Relative path | Creator | Original source URL or local original and revision | Edits | Licence and version | Evidence location | Required credit and where supplied |
|---|---|---|---|---|---|---|
| | | | | | | |

## Local checks

- [ ] Run `python pipeline.py ui check NAME`. Save output, reconcile the file
  count with replacements and review each stretch or transparency warning.
  Zero replacements can pass this check. It cannot establish completeness.
- [ ] Run `python pipeline.py ui build NAME`. Record exit status and the
  engine's separate `Validated` message. If the checker is absent, leave
  validation pending even when the build succeeds.
- [ ] Inspect `build/system.json` for the intended title images and font
  families and files. `fonts/main.ttf` applies first, then `fonts/menu.ttf`
  and `fonts/fight.ttf` override their roles. Compare `build/fight.json`
  texture dimensions with the actual bar PNGs.

## Editor review

Use **File > Export Match Pack > Screenpack > Change** with
`ui/NAME/build/screenpack.json`. Export to a fresh folder and use **Play Match
Pack**. Record the pack path and an observation, screenshot reference and
pass/fail for each row. The automated preview covers only the title.

- [ ] Title background and logo are visible, undistorted and clear of menu
  choices. Engine name visibility matches `show_engine_name` when a logo is used.
- [ ] Navigate title, options, select, VS and pause. Check panel contrast,
  selection highlights, both players' cursors and locked choices.
- [ ] Check menu labels, long fighter names, timer and numbers for intended
  fonts, missing glyphs, clipping and readability.
- [ ] On both sides take damage and change gauge levels. Check health, lost
  and empty strips, gauge fills, alignment and round win marks.
- [ ] Record failures and repeat affected checks after rebuilding and
  re-exporting. Keep editor acceptance pending until all areas pass.
