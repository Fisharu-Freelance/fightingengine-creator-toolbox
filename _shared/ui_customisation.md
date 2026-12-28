# Changing the look of FightingEngine 0.1.0 (everything that is not a character)

## With the tool
Everybody makes their own theme; the engine's files are never changed. Works for menus, title, logo, fonts, colours, menu sounds and the fight's bars and signs.
```powershell
.\pipeline ui new MyTheme
```
Put your pictures into `ui/MyTheme` (`FILES.md` there lists names and sizes, `originals/` shows the engine's own, `theme.ini` has colours and the place of the logo). What you leave out stays as it is. Then:
```powershell
.\pipeline ui check MyTheme
```
```powershell
.\pipeline ui build MyTheme
```
**You should see** `Nothing is wrong` and `engine's checker: Validated MyTheme`. Choose the file it names when you export a match pack. `ui preview MyTheme <exported pack>` takes a picture of the title screen, `ui install` / `ui remove` put the theme next to the engine's own.

Not in the tool: portraits (they belong to the character), round calls (engine-wide), music, and the layout of the screens.

Researched 2026-12-28 by reading only; **nothing was run in the engine**. `<engine>` = the install folder.
Tags: **[doc]** shipped guide `<engine>\SDK\Documentation\en\guide\`, **[web]** fightingengine.com/docs, **[file]** seen in an engine file
(for `.exe`/`.pyc`: a readable text string, so behaviour is not proven), **[?]** guess or untested.
`import_tool/CUSTOMIZABLE.md` and `ENGINE_FACTS.md` cover the same ground more briefly; this file answers some of their open items.

## The short version
- Almost all of it is one folder of loose files, a **screenpack**: `<engine>\Screenpacks\Default\` ("NIGHT SKY"). PNG, WAV, TTF and JSON. No unpacking. [file][doc][web]
- A screenpack is **per game/pack, not per character**. Copy it, change the copy. Do not edit `Default`. [doc]
- Use it: editor **File > Export Match Pack... > Screenpack > Change...** (the pack carries it as `Screenpacks/Default/`), then **Play Match Pack**. [doc][web]
- Editor emulator: a menu item **Choose Screen Pack...** exists and swaps the HUD live (`F1` shows the HUD). [file: editor strings][?]
- The player also has **Options > Load Screenpack** and a `--screenpack <folder>` switch. [file]
- **Exception:** the big round calls (ROUND n, FIGHT, K.O. ...) and announcer come from `<engine>\Runtime\round-calls\`, outside the screenpack. [file]

## Files of a screenpack
| File | Holds |
|---|---|
| `screenpack.json` | `format: fightingengine.screenpack`, `version: 1`, `name`, `license` [doc] |
| `system.json` | `info`, `palette`, `files` (fonts, sounds, fight), `fade`, `slide`, `music`, `animations`, `screens` [doc][file] |
| `fight.json` | health bars, gauge layout, combo callouts, `textures` [doc][file] |
| `LICENSE.txt`, `NOTICE.txt` | keep them [doc] |

Screens in `system.json`: title, options, select, vs, pause (these five required [doc]); also hud, loading, stage_select, command_list, controls,
practice_settings, practice_rules, training, training_random, input_display, load_error. [file]
A screen is a list of elements (`image`, `text`, `rect`, `portrait`, `anim`, `pad`) with x, y, width, height, `window` (crop), `velocity`, `tile`,
`animate`, `visible_when`, plus a `menu` or `grid`. Canvas 1280 x 720. [file]

## What can be changed
Whole-pack scope and shipped with an export unless said otherwise. Sizes are the default files (PNG, 8-bit RGBA unless noted).

| Element | How | Art | Sure? |
|---|---|---|---|
| Title background | `sky.png`, `snow-0/1.png` (scrolling layers) | 854x240 RGB; 427x240; drawn scaled up, so bigger art works | [file], size freedom [?] |
| Logo | no logo key: add an `image` element to `screens.title`, delete the "FIGHTING ENGINE" `text` element | any PNG with alpha; set width/height | [file][?] |
| Animated logo | `animations` + an `anim` element (as the VS emblem does) | numbered PNG frames, times in frames | [file][?] |
| Menus (title, pause, options) | labels, place, colours in `screens.*.menu`; `palette`; panels `menu-panel.png` 320x62, `menu-band.png` 160x14 | RGBA 0-1 colours | [file] |
| Fonts | `files.fonts.<role>`: `family`, `file`, `size`, `raster`, `weight` | **TTF**; `family` must be the font's own name. Menu text uses Windows fonts (Gulim, Malgun Gothic), so change every role | [file]; OTF [?] |
| Character select | `screens.select.grid` (columns, rows, cell size, portrait box); `menu-cell.png`, `menu-p1-on/done.png`, `menu-p2-on/done.png` | 27x27 | [file] |
| VS and loading screens | `screens.vs`, `screens.loading`; `menu-vs.png` 72x44 | | [file] |
| Health bars | `fight.json` `textures.health`, `lost`, `empty`; place/size in `sides`, `mugen_layers`, `fill_pixels`, `bar_height` | 4x15 strips stretched to 508x30. Same size first; `width`/`height` in `textures` must match the PNG | [doc][file] |
| Screenpack gauges | `textures.gauge`, `gauge-fill`; `fight.json` `gauges` | 4x6 | [doc][file] |
| A character's own gauge | editor: Character > Advanced > Character Code > **Bar style** (PNG layers, digit strips, animation). **Per character** | 16 bars, 64 images and 262,144 pixels per bar | [doc 14] |
| Frame/ornament around the bars | add `image` elements to `screens.hud` | any PNG with alpha | [file][?] |
| Timer, names, combo text, "WINS" | `screens.hud` text elements (`{timer}`, `{p1_name}`, `{p1_combo} HITS`, `{round_winner}`); the outline is 8 copies of the text | font + colour | [file] |
| Win marks | `win-on.png`, `win-off.png` | 15x15, drawn 30x30 | [file] |
| Counter / punish callouts | `callout-counter.png`, `callout-punish.png`; `fight.json` `combo` | 192x33 | [file] |
| Banners in the screenpack | `ready`, `fight`, `ko`, `double-ko`, `time-up`, `ring-out`, `perfect` `.png`, shown by `visible_when` | e.g. `ko` 214x78, `ready` 271x64; drawn at 2x | [file]; may be hidden by round calls [?] |
| Round calls + announcer | **engine-wide**: `<engine>\Runtime\round-calls\` PNG + WAV; `round-calls.json` has picture sizes, anchor `axis`, timing, sound | RGBA; WAV 44.1 kHz stereo 16-bit. Keep names; update width/height/axis if the size changes | [file]; lost on update [?]; **not** in packs (QA-1 has none) |
| Fighter portraits | character folder `portraits\portrait.png`, `portrait_large.png`; **per character** | 253x253 and 253x144 RGBA; select draws the large one at 747x420 | [file]; larger art [?] |
| Portrait in the fight HUD | none by default; try a `portrait` element in `screens.hud` | | [?] |
| Menu sounds | `files.sounds` `move`, `confirm`, `back` | WAV 44.1 kHz mono 16-bit | [file] |
| Music | `system.json` `music` (empty by default); entries have `file`, `volume` | WAV (MP3/OGG: assume no). Which key names a screen is unknown | [file: checker strings][?] |
| Hit effects, move effects | **per character**: `effects\<set>\` (`hit-effects.json` + PNG), move fields `hit_effect`, `guard_effect`; editor Content > Effects | RGBA 32x32 to 640x448; texture must be in the character's folder | [file][web media.html] |
| Hit sounds | per character: `audio\<bank>\bank.json`; editor Import Sound | 16-bit PCM WAV | [web][file] |
| Own icons on screen (status, meters) | per character `DrawSprite`, `DrawBar`, `DrawRadial`, `DrawText` | PNG beside `character.fedef`, up to 262,144 pixels | [doc 16] |
| Stage thumbnail | stage select shows a render made by the engine; `preview.png` is the likely file | | [file][?] |

Portraits: the pipeline's generated projects (e.g. `Paul`) have no `portraits\` folder, so those fighters have no picture on select. [file]

## Keeping and shipping changes
| Where the art is | Engine update | Export / share |
|---|---|---|
| Own screenpack folder outside `<engine>` | stays [?: a new engine version may want new keys or screens] | carried in the match pack [doc] |
| Edited `Screenpacks\Default` | probably overwritten [?] | is the export default |
| `Runtime\round-calls` | probably overwritten [?] | not carried; each PC needs it |
| Portraits, effects in a generated project | stays, but **a rebuild deletes it** (AGENTS.md): keep sources in `characters/<name>/` | carried |

A pack needs FightingEngine to play. [web] A screenpack that uses `extends` cannot be exported: always build a full copy. [doc]

## Not possible in 0.1.0, or not found
| Wanted | Status | Instead |
|---|---|---|
| Different screenpack, HUD or banners per character | not found: one screenpack per pack | per-character gauges, `Draw*` pictures, effects, intro states |
| Round calls shipped inside a theme | not found | screenpack banners (if test 2 allows), or each PC installs them |
| Victory, continue, game-over or story screens | not in the screen list [file] | result text on the HUD, `result_motion`, a win pose |
| Video or storyboard intro | not found (the MUGEN reader says storyboards are unsupported [file]) | `anim` element on the title |
| MP3/OGG music | not supported by the MUGEN reader; assume WAV only | convert to WAV |
| Exe icon, installer, editor's own logo | inside the program or not a theme item | none |
| Online screens | online play is off [doc] | - |
| MUGEN screenpack as is | player reads `system.def` partly (no bitmap fonts, power bars, round announcements, fight FX) [file]; **export needs `screenpack.json`** [doc] | convert the art by hand |

## By hand
1. Copy `<engine>\Screenpacks\Default` to a folder outside the engine, e.g. `ui\MySky`. [doc]
2. Set `name` in `screenpack.json` and `info.name` in `system.json` to the same new name; keep the licence files. [doc]
3. Replace pictures and sounds, keeping file names (start with the same pixel size). [doc]
4. Fonts: copy the TTF into `fonts\`, set `family` and `file` in `files.fonts`.
5. Logo: in `screens.title.elements` add `{"type":"image","image":"logo.png","x":340,"y":120,"width":600,"height":240}`; remove the title text. [?]
6. Editor: File > Export Match Pack... > Screenpack > Change... > your `screenpack.json`, export to a **new** folder, Play Match Pack. [doc]
7. Undo: choose `Default` again. Nothing in the engine was changed.
8. Round calls only: first copy `<engine>\Runtime\round-calls` somewhere safe, then replace files; undo by copying back.

## Next for the tool
Portraits from `characters/<name>/art/` in the character build; music (which key names a screen is unknown); round calls only if the user wants them, because they change the installed engine.

## Quick tests in the editor (they settle the [?] above)
1. Copy `Default`, rename it, add a logo image and one other font. In the editor pick **Choose Screen Pack...**: note which menu has it and whether the
   emulator changes (`F1`). Then Export Match Pack with it and Play: logo, font, title screen.
2. Make `ko.png` and `ready.png` bright magenta, and separately mark one picture in a **backup-protected** copy of `round-calls`. Play a round: which
   one shows - the screenpack banner, the round call, or both? Does `round_text` change it?
3. Health bar strips and `portrait_large.png` at double size (update `textures` width/height): sharp, or wrong?
4. Add `"music": {"title": {"file": "title.wav", "volume": 1}}`. Heard? If the pack is refused, note the message (it may name the right key).
5. Add a `portrait` element (`side` 0) to `screens.hud` and drop a custom `preview.png` in a stage folder: does either appear?
