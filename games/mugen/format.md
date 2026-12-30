# MUGEN characters

A MUGEN character is plain text plus two containers, so any of them can be read: `python games/mugen/tools/mugen_read.py <folder> [out.json]`.

| File | Holds |
|---|---|
| `.def` | name, author, date, names of the other files |
| `.cmd` | inputs (`~` = release, `/` = hold, a b c = kicks, x y z = punches, s = start) and which state each starts |
| `.cns`, `.st` | states: speed, power, hits (`HitDef`: damage, stun, launch), projectiles, helpers |
| `.air` | animations: sprites with ticks, boxes (1 = hits, 2 = can be hit) |
| `.sff` | sprites (version 1: PCX with 256 colours), `.act` = palettes |
| `.snd` | sounds (WAV) |

60 ticks a second, life 1000 unless the character says otherwise. A first hit box of `[]` with damage means that the hit comes from a helper or projectile, or that the animation changes during the move.
Not read by the tool: triggers that change a move while it runs. Read those in the `.cns`.

**A 3D version** needs a model and new motions: the sprites give key poses, timing and boxes, not a skeleton.

## Donald
kishio's original, version of 18 February 2010 (the last), given by the user on 28 December 2026: 157 states, 168 animations, 314 sprites, 55 sounds. Life 1000. Unpacked to `01_extract/raw/mugen/donald/`; the archive also has a few files with Japanese names that Windows' `tar` skips (probably the readme).
Own anti-air: forward, down, down-forward + kick (states 1050, 1053). Specials: qcf+x (1000), qcf+a (1200), qcb+a (1600), hcf+b (1205); supers with two quarter circles.
Palette 12 ("Black Donald"; the `.cns` asks for `palno = 12` in 68 places) is a harder boss version (acts during hits, six jumps, no combo scaling): not for our balance.
Move list, rules and the plan for 3D: `characters/donald/plan.md`. Sprites: colour number n of a picture is entry 255 - n of the `.act` file; pictures without a palette of their own use the first one.
