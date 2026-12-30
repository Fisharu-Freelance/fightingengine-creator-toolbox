# Task 1: clip index
**Make:** `clip_index.py`. **Read:** `FORMATS.md` (source.json, spec, clips.json), `sample/source.json`, `sample/spec.json`.

    python clip_index.py sample/source.json -o clips.json

1. Read source.json and the spec it names.
2. Write one clip for each state that has hits, by the table in FORMATS.md.
3. Print one line: `<number> clips written to <file>`.

Several source files may be given; their clips go into one list. Two clips with the same id: stop with a message and exit code 1, write nothing.
A missing file or key `spec`: a one-line message and exit code 1, no traceback.

**Size:** about 60 lines. **Not part of it:** pictures, suggestions, anything about one certain game. No game or fighter name may appear in the code.
**Done when:** `python check.py 1` prints PASS.
