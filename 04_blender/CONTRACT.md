# Stage 4: Blender build
One job: a clean model on its original skeleton, exported with the FightingEngine add-on.

**Inputs:** stage 2's model, textures and first clips. The add-on "FightingEngine Rig & Reactions" (Blender 4.0+, Windows).

**Process**
1. Import; keep the ORIGINAL skeleton (Rigify only for new hand-made motion).
2. Merge weights of helper bones into the bones the clips move. Join parts, plain Principled materials, apply scale (mirrored scale too), no shape keys or modifiers,
   bake constraints, drivers and NLA.
3. Limits: height 1.2-2.6 m, at most 16 weights per vertex, at most 512 bones, no unbound meshes. Needed roles: pelvis, head, spine or chest, and on both sides
   upper arm, forearm, hand, thigh, shin, foot.
4. FE tab: source game, name; Connect automatically, review every role, set Forward; save a T pose (arms under 15 degrees) or A pose (25-65), not an
   idle's first frame. `T_Pose` and `A_Pose` are reserved clip names.
5. Test both ways: the mannequin's idle on the character, the character's motion on the mannequin. Then make the editor folder.

Face and weapon motion don't transfer.

**Outputs:** the .blend and the add-on's folder (local only), imported in the editor as a new character sheet.

**Check:** the add-on's model check is clean; playback is right from the front and the side.
