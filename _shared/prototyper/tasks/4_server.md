# Task 4: server
**Make:** `picker_server.py`. **Read:** `FORMATS.md`, `suggest.py`, `tune.py` (use their functions, do not copy their rules).

    python picker_server.py <work folder> [port]        # port: 8766 if not given

The work folder holds `clips.json`, perhaps `pictures/`, and receives the saved prototypes. `slots.json` and `picker.html` lie next to the program.
Print the address when it is ready, with `flush=True`.
FightingEngine's Python does not look for modules next to the program: before importing `suggest` and `tune`, do `sys.path.insert(0, <folder of this file>)`.

| Request | Answer |
|---|---|
| `GET /` | `picker.html` |
| `GET /api/data?style=rushdown&name=jessica` | `{"slots": content of slots.json, "clips": [...], "suggestions": {...}, "saved": prototype or null}`. No style: `all_round`. No name: `saved` is null |
| `GET /pictures/...` | the .webp out of the work folder's `pictures`, or 404 |
| `POST /api/warn` with `{"slot": id, "clip": id, "tune": {}}` | `{"warnings": [...]}`; unknown slot or clip: 400 |
| `POST /api/save` with a prototype | checks it with `problems()`: 400 and `{"problems": [...]}`, or writes `<work folder>/<name>/prototype.json` and answers `{"saved": path}` |
| anything else | 404 |

Safety, all of it checked:
- Listen on `127.0.0.1` only. Refuse (403) a request whose `Host` is not `127.0.0.1:<port>` or `localhost:<port>`.
- Refuse (403) a POST whose `Origin` is not `http://` + one of these two; a missing one is refused too.
- A picture path must stay inside `pictures` after `..` and `%2e` are resolved.
- A body over 1 MB: 413. A body that is not JSON: 400. A bad `name` or `style` in the address: 400.
- Save by writing `prototype.json.tmp` first, then `os.replace`.

Use `http.server.ThreadingHTTPServer`. **Size:** about 120 lines. **Done when:** `python check.py 4` prints PASS.
