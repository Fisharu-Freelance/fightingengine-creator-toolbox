# Stage 3 — Character spec
**Input:** normalized data + movelist/frame-data sources. **Output:** `character_spec.json` validated against `schema.json`.
Fill one move at a time: id, name, input notation, stance, startup, active range, total frames, damage, level (high/mid/low/special_mid/unblockable), on hit/block/CH, reaction kind, hitbox bones, clip name, sounds, cancels/transitions.
Mark every value with its source (game data / wiki / measured). Never invent frame data: leave null and flag.
**Gate:** schema validation passes; no move without clip + startup + level.
