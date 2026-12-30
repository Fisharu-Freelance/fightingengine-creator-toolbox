# Task 2: suggestions
**Make:** `suggest.py`. **Read:** `FORMATS.md` (clips.json, slots.json, Suggestions), `slots.json`, `sample/clips.json`.

    def suggest(clips, slots, style):      # clips = the list, slots = the whole content of slots.json
    python suggest.py sample/clips.json rushdown       # prints the result as JSON

Plain rules, no randomness. Go through the slots in their order. For each slot:
1. **Fit:** keep clips whose values are in every list of `must`. Leave out clips with `follow_up` true.
2. **Rank:** goal = `target_frame` + `style_shift[style]`. Sort by distance of `hit_frame` from the goal, then by `damage` (null = 0): lower first if the
   slot's `prefer_damage` is `low`, otherwise higher first (also if the key is missing), then `id`.
3. **Suggestion:** the first ranked clip that is not already the suggestion of an earlier slot. None left: the slot gets `[]`.
4. **Alternatives:** go on through the ranked list from its start, skip the suggestion, and add clips until there are 3 in all.
   Skip a clip if one already in this slot has the same `hit_frame`, `damage` and `limb` (three nearly equal jump punches are no choice).
   An alternative may also appear in other slots.

Unknown style: `ValueError`; as a command, a one-line message and exit code 1.

**Size:** about 50 lines. **Done when:** `python check.py 2` prints PASS.
