# Stage 4 — Blender build
**Input:** `normalized/model.glb`, anims. **Output:** FE editor folder from the add-on.
1. Import; keep the ORIGINAL skeleton (Rigify only for new hand-made animation).
2. Join mesh parts, merge materials to plain Principled, apply scale, remove shape keys/modifiers, bake constraints/NLA.
3. Check height 1.2–2.6 m, weights ≤16/vertex, no unbound meshes.
4. FE tab: Source game, Character name; Connect automatically, review every role, set Forward; save T/A reference pose (not an idle's first frame).
5. Test both ways (mannequin idle on Paul, Paul motion on mannequin). Add clips with unique names. Make editor folder.
**Gate:** add-on model check clean; test playback correct from front and side.
