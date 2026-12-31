# Tekken 3 extraction status

**Blocked.** The [format notes](format.md) describe the US PlayStation disc (SLUS-00402). Face decoding and texture identification remain unresolved.

The [route card](route.json) accepts no input and lists no extraction steps.
Run `python pipeline.py route tekken3` from the repository root.
Expect `[unknown]`, `Input: unknown`, this guide and `BLOCKED` (exit 1).
This checks only the catalogue.
