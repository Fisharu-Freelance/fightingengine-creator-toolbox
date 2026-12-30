# Task 3: warnings
**Make:** `tune.py`. **Read:** `FORMATS.md` (slots.json, prototype.json), `slots.json`.

    def warnings(slot, clip, tune):        # one slot out of slots.json, one clip out of clips.json, dict; returns a list of texts
    def problems(prototype, clips, slots): # checks a whole prototype.json; returns a list of texts, empty = valid

**warnings:** a value in `tune` replaces the clip's. One text for each broken limit in `warn`:
- `hit_frame` below `hit_frame_min`
- `damage_percent` above `damage_percent_max`

A value exactly on the limit is fine. A null value gives no warning. Each text names the value and the limit, for example
`Hits on frame 8; launchers here start at 12 or later.` These are hints: they never stop anybody from saving.

**problems:** one text for each broken rule in the prototype.json table: name, style, weight, unknown slot, unknown clip, unknown key in `tune`, value out of range or
of the wrong type (`true` is not a number). It must never raise an error, whatever JSON it is given (a list, a number, `picks` missing).

**Size:** about 70 lines. **Done when:** `python check.py 3` prints PASS.
