# Character Select Studio (CT-019)

Lay out the character and stage select screens and create both fighter portraits.
This lane does not
change combat, the roster builder, the installed default screenpack, or the QA4 release gate.
The first target is FightingEngine 0.1.0.

## Use the layout preview

The Studio uses the Design Bible V1 Chaotix 32X palette: dark ultraviolet panels,
lavender text, magenta for Add icon, cyan for editor selection, and gold for the default
cursor and countdown. This palette styles the editor and its placeholders, not a native
screenpack or any uploaded artwork.

1. Open [Character Select Studio](../05_generate/character_select/studio.html) in Chrome
   or Edge. The **Character Select** and **Stage Select** tabs have independent layouts
   with the same controls and a 1280 × 720 design area.
2. Choose an element and click **Add icon**. The palette is based on the installed default
   screenpack's grid, cursor artwork, portraits, images, text, stage name and rectangles.
   The Properties panel identifies Studio-only behavior. A movable cursor in Studio is a
   mockup; in the engine, the cursor follows the roster grid.
3. Drag to move, optionally snapping to 16 px. For precise moves, use arrow keys, Shift +
   arrows (16 px), or enter X/Y and width/height. To add non-interactive art, choose
   **Image / decoration / backdrop**, click **Add icon**, then use **Upload image** in
   Properties. Transparent PNGs show the layers beneath them. Use **Layers** to select,
   reorder, hide or lock the placement of an item. **Clean preview** hides the guides
   and selection outlines and disables dragging on the canvas.
4. Add **Select timer** to preview a countdown with a local font, font scale and color.
   Upload digit artwork individually; missing digits fall back to the font. The Studio
   countdown does not lock selections or enforce an in-game deadline.
5. Add **Highlighted fighter** and upload distinct stills or muted MP4/WebM clips for
   highlight and confirm. Use **Test highlight** and **Test confirm** to play them; the
   featured portrait remains the fallback. These buttons simulate events; they are not
   hooked up to cursor navigation or engine animation clips.

Every image upload accepts GIF. Layout artwork, timer digits and action previews use the
original animated GIF; portrait cropping and screenpack export use a still frame.
The editable layouts and media are session-only; closing or
reloading the page discards edits. Do not use the preview as proof of runtime support.

## Export to FightingEngine 0.1.0

1. In Studio, click **Export screenpack**. For **Base screenpack folder**, select the
   installed `Screenpacks/Default` folder (the one containing `screenpack.json` and
   `system.json`), or a complete compatible 1280 × 720 screenpack folder.
2. Name the screenpack and click **Build screenpack ZIP**. Review the export notes,
   then click **Download screenpack ZIP** and extract it into a new folder. The ZIP
   replaces only the base's two select layouts and includes their new artwork. It keeps
   the other screens, HUD, and base assets; it does not change your roster or your original pack.
3. In FightingEngine, choose **File > Export Match Pack… > Screenpack > Change…**,
   select the extracted `screenpack.json`, and export to a new match-pack folder.
4. Choose **File > Play Match Pack…** and open the exported `roster.json` to check both
   players, the last roster slot, and Stage Select.

Character Select needs one visible roster grid. Its slot count and behavior come from
the base; Studio controls its position and size. The exporter combines the base grid's
slot frames into one PNG to reduce texture changes in 0.1.0. Use **Player** on fighter portrait and
cursor layers to bind them to P1 or P2 independently of stacking order. Keep `{p1_name}`
and `{p2_name}` in text layers for live names. Cursor art replaces the base's highlight
art, not its confirm art, and follows the grid. Stage preview uses the selected stage
unless you upload fixed artwork. Hidden layers, countdowns, and custom fighter action
clips are not exported. Transparent art is packaged as PNG; GIFs become still PNGs.
The ZIP is engine-ready data, not an editable Studio project or a standalone game.

### Manual smoke test (about 5–10 minutes with a lineup ready)

Use the FightingEngine 0.1.0 editor and a test lineup with two distinct fighters and
two stages. Use new output folders; don't overwrite your current pack. Mark each case
**Pass**, **Fail**, or **Blocked**. No rebuild or JSON editing is needed.

| ID | Do this | Pass if |
|---|---|---|
| CS-01 | In Studio, add `STUDIO TEST` as a text layer on Character Select, move the roster grid somewhere obvious, and upload a transparent PNG decoration. Export using the Default base and extract the ZIP. | The ZIP builds and the extracted folder contains `screenpack.json` and the new artwork. |
| CS-02 | In the editor, open your test lineup in **File > Export Match Pack…**. Under **Screenpack > Change…**, pick the extracted `screenpack.json`. Export to a new folder. Open that folder's `roster.json` with **File > Play Match Pack…**. | No import or export errors. The title screen still appears; Character Select shows your label, moved grid, and PNG with no opaque box behind it. |
| CS-03 | Move both players' cursors, select different fighters, and confirm. Navigate to the last occupied slot; if you already have an 8–10 fighter lineup, use it for this check. | Each cursor follows its player and shows the confirm state. Names and featured portraits match each selection. The last occupied slot and cursor still draw. With fewer than eight fighters, mark the large-roster check **Blocked**. |
| CS-04 | On Stage Select, switch between the two stages, then confirm the second. | Stage name and preview update, the match loads on the selected stage, and the base fight HUD is still present. |

For a failure, record the case ID, exact step, expected vs. actual, and any error
text or screenshot. Keep the ZIP and exported match pack for reproduction.

## Use the portrait editor

1. Open [Character Select Studio](../05_generate/character_select/studio.html) from the
   checkout in Chrome or Edge. No server or installation is required. Files stay in the tab.
2. Choose a roster image. The featured portrait starts with the same source. To use a
   different pose or illustration for the featured portrait, choose a separate source.
3. Frame the square and wide crops independently with zoom and pan, then download
   `portrait.png` (253 × 253) and `portrait_large.png` (253 × 144). Transparent PNG
   input retains transparency. Keep the original source images; the tab does not save edits.
4. For a Toolbox-generated fighter, keep both PNGs in
   `04_blender/renders/portraits/<ProjectName>/`. The character build uses the project
   folder's exact name to find them. Preserve a copy if rerendering with `portrait.py`,
   which uses the same directory. Do not treat a generated project as the source of record.

### By hand / editor check

For a standalone project, work on a copy. Put the PNGs in its `portraits/` folder and set
`character.json` keys `portrait` and `portrait_large` to `portraits/portrait.png` and
`portraits/portrait_large.png`, respectively. The two values are relative to `character.json`.

In the editor, export to a **new** match-pack folder with two distinctly named fighters
and visibly different portraits. Open the result using **File > Play Match Pack** and
select its `roster.json`. Check the grid art, the highlighted fighter on both sides, P2
mirroring/crop, selection confirmation and the return from VS/Back. Repeat for a fresh
build from the retained inputs. On a pack large enough to trigger the known frame/portrait
budget issue, verify the last slots and both cursors with the existing [frame repair tool](../05_generate/tools/select_frames.py).
Record the engine version and editor screenshots; the Studio preview cannot close this gate.

## Delivery stages

| Stage | Deliverable | Acceptance |
|---|---|---|
| 1. Portraits | Offline editor with independent crop, zoom and PNG export. | Browser checks pass; two different fighters keep their art through rebuild and editor-driven export. Browser passed; editor pending. |
| 2. Layout | Canvas, layers, and new screenpack ZIP export for both select screens. Editable project save/reopen is separate. | Browser ZIP checks and FightingEngine 0.1.0's screenpack checker passed. Match-pack export and both players/last-slot rendering in the editor still need a manual check. |
| 3. Selection pose | Per fighter: optional idle loop on highlight and one-shot confirm pose, with camera framing. Author from the fighter's own rig and clips; keep the large PNG as the fallback. | A two-fighter probe shows the correct pose per player, cancels stale playback when the cursor moves, and keeps browsing responsive. A baked image sequence is a separate option only if the player can bind it to the selection; otherwise it is Studio-only. |
| 4. Expressions | On the VS/match-intro screen, offer a neutral face and up to four optional expressions per fighter. Test tap-to-play per player first. Prefer named morphs or facial-bone clips where the renderer supports them; allow authored face images in the Studio and neutral/no-op for unmapped slots. | Two controllers trigger only their own fighter's face; the input neither locks a fighter nor delays match start; Back, rematch, and missing expression assets reset safely. Add a reduced-motion option before shipping. |

### Engine boundary

The shipped [screenpack manual](https://fightingengine.com/docs/screenpacks.html) documents
screenpack definitions, export and a required select and VS screen. The installed default
also has side-specific `portrait` elements and `p1_card_pending` / `p2_card_pending` states.
The shipped `render_character_card.exe` reports `render_character_card <view.json> <new-output.png>`:
that is evidence of a still-card tool, not an animation, a stable recipe format, or an input hook.
The shipped documentation checked so far does not establish fighter-bound animated previews,
menu-time facial-rig playback, or independent expression inputs. For the capability probe, use
copied screenpacks and the stock sample fighter, check the documented assets and tool help,
and test one colored frame sequence and one observable per-side interaction in a fresh pack.
Static validation alone cannot prove either behavior.

### Other useful additions, in priority order

1. Save/reopen a project with its media; add undo/redo and duplicate layers.
2. Add more pre-export checks for missing base assets and off-screen elements.
3. Add a clean playtest view with separate P1/P2 inputs, cursor/confirm states, a full roster
   and stage cycling. Include large-roster scrolling, empty/random slots and the final slot.
4. Share typography, palette, backdrop artwork and spacing across the two tabs, with
   per-screen overrides. Add alignment guides and optional P1/P2 mirroring.
5. Define timer rules (off, pause, expiry behavior) and accessibility options before
   enabling a runtime countdown. Keep the VS expression controls in their own preview.

Keep the Studio preview independent from FightingEngine capability. If a capability cannot be
verified, keep that feature in Studio only and ship native static portraits as the fallback.
A true pre-fight face-off, if unavailable natively, is a separate engine feature request; do not
patch installed binaries or ship a competing launch path. No assets from the inspiration games
are needed or bundled.

## Automated check

From the repository root run `python 07_test/tools/check_character_select_browser.py`.
It launches headless Chrome or Edge and serves the Studio, harness, and explicit export
test endpoints on loopback.
It checks portrait export, cropping and invalid replacement, plus layout placement by both
drag and keyboard, layer order, digit fallback, stage isolation and a confirm pose preview.
The harness builds a ZIP from an installed Default pack (or a minimal synthetic base when
the engine is absent). The runner inspects its assets and native fields, compares unrelated
settings to the base, and runs `check_screen_pack.exe` when installed. Neither check proves
native editor import, match-pack export, or in-game visuals.
