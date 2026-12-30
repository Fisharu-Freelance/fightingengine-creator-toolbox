# Task 5: page
**Make:** `picker.html`, one file with its own CSS and JavaScript. **Read:** `FORMATS.md`, `tasks/4_server.md`.
To look at it: `python picker_server.py sample` (the sample folder already has a `clips.json`).

**Top:** name (`id="name"`), play style (`id="style"`), weight (`id="weight"`), a switch "only the six trial slots" (`id="trial"`, on at the start), and `Save my picks` (`id="save"`).
**One row per slot** (`data-slot="<id>"`): label, then the suggested clips as cards (`data-clip="<id>"`), then "Every clip" and "Nothing".
- The first card is marked "suggested" and is picked from the start.
- A card shows: picture (missing file: a grey box with the name), name, hit frame, level, damage in %, and a bar over all frames with the hit part coloured.
- The picked card must be recognisable without colour: border and the word "picked".
- "Every clip" opens the whole list with filters for level and slowest hit frame. Picking there puts the clip in the row.
- Under the picked card: sliders for hit frame, damage, reach and advantage on block, with the ranges of FORMATS.md, and "reset". An unknown value starts as "not set".
  After a change ask `/api/warn` (wait 200 ms) and show the texts.

**Behaviour**
- Changing the style loads new suggestions, but keeps every pick the person made and every slot with a slider change.
- Entering a name that was saved before offers to load it. Nothing is replaced without asking.
- Saving shows the path, or the list of problems. Leaving with unsaved changes asks first.

**Rules:** no libraries, no address outside this server. Text from the data goes in with `textContent`, never `innerHTML`. Works with the keyboard and at 1000 px width.
**Done when:** `python check.py 5` prints PASS **and** a person has gone through this list:
1. All 19 rows appear with the trial switch off, 6 with it on.
2. Pick another card, change the style: the pick stays.
3. Move a slider past a limit: a warning appears; reset: it goes.
4. Save, reload the page, enter the same name, load: the same picks.
