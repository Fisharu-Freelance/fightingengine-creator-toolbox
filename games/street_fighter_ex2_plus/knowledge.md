# Street Fighter EX2 Plus knowledge: data facts and symptom → cause → fix

All [data] unless marked. Addresses are those of the running program.

## Formats
- **.PAC** = table of u32 offsets, then the sections. Sounds: offset of the VAB header, offset of the body.
- **Rate of a sound** = 44100 x 2^((60 - centre + shift/128)/12). It gives almost exactly 8000, 12000 and 16000 Hz, which confirms it.
- **PxxX.PAC**: 0 hurt spheres (0x00), 256 attack records of 32 bytes (0xa0), hit spheres (0x20a0); 1 hit timing, u32 table by motion number;
  2 unknown (256 u16); 3 motions; 4 model.
- **Hit timing**: 3 attack numbers, 6 hit spheres, 4 extra hurt spheres, then three lists of (start, length, mask) that end with 0xff: active windows
  (bits 6-7 choose the attack), extra hurt spheres, body groups that cannot be hit.
- **Attack record**: +1 damage row, +2 bit 0 crouching guard fails, bit 1 standing guard fails, +4 hit number and push, +9 gauge, +0xc flags
  (0x02 more chip, 0x20/0x40 grab, 0x80 beats other hits, 0x100 no combo scaling, 0x400 reflects projectiles, 0x1000 destroys projectiles).
- **Motion**: 8 bytes head (flags: 1 travel, 2 poses held for several frames), 8 bytes per pose, end mark (stop, loop, go to). The first pose is complete, later ones
  hold differences of 0, 2 or 4 bytes a bone. Check: all 3,702 poses that follow another one start where the one before ends.
- **Motion numbers**: high byte = bank. 0-2 shared (`BAS.PAC`), 3 = the fighter's own. Some normals are shared by all fighters (0x200-0x20e).

## Symptom → fix log
| Symptom | Cause | Fix (where) |
|---|---|---|
| Legs fly apart in the preview | angles applied in another order | Z x Y x X (`ex2_motion.quaternion`) |
| Sounds too slow or fast | played at 44100 Hz | rate from the tone (`ex2_sound.py`) |
| "No module named ex2_motion" | the engine's Python doesn't look in the script's folder | the tools add it themselves |
