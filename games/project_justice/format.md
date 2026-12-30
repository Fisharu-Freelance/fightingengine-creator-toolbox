# Project Justice (Rival Schools 2, Dreamcast, Europe): the disc

State: 28 December 2026. Worked out from the user's disc; helped by the [notes on the first game](https://github.com/openkumite/ok_rival_schools_converter/blob/HEAD/docs/FORMATS.md), whose structures it shares.
Tools: `tools/pj_read.py` (`list`, `moves`, `preview`), `tools/pj_moves.py` (a fighter's move table), `tools/pj_extract.py` (everything of one fighter). They read the disc image directly, nothing needs unpacking. No encryption met in the files used.

| File | Content | State |
|---|---|---|
| `UPLMDL.AFS` | 42 fighter models, packed | **read:** shapes and skeleton, 25 fighters looked at |
| `XPLTEX.AFS` | 336 texture files (more than one costume each), packed | **read** |
| `WPLMOT.AFS` | 92 motion files, not packed | **read**; checked on two fighters |
| `1ST_READ.BIN` | program with commands, states, hits and move names; loaded at `0x0C010000` | **read:** commands, cancels, hits, throws, see below |
| `YPLPACK.AFS` | a fighter's sounds, model and motions together | recognised |
| `ZADX0-2.AFS` | music and voices in ADX, a well-known format | recognised |
| `WGAME.AFS` | 0-9 effects and shared pictures, 10-11 effects, **12-21 the ten stages** | **read:** `tools/pj_stage.py`, textures and shapes; where the program moves things to is not read |
| `UDCSDM.AFS` | drawn pictures of the story: 100 blocks of 2304 sectors, each four times the same packs, 256 px RGB565 / ARGB4444 | recognised |
| `3SYS.BIN` | looks like random filler | not needed |

**Packing:** a u16 of flags, then one u16 per flag from the top bit: 0 = as it is, 1 = copy (top 5 bits length, low 11 how far back, in u16). Length 0: the next u16 says. Copy of 0 from 0 = end.
**Model:** a table of addresses; the first is a list of textures, the others are nodes: flags, shape, place (3 floats), turn (3 whole numbers), scale (3 floats), child, sibling. Shapes are Sega's NAOMI format. 1 unit = 1 cm.
Hands, faces and weapons appear several times in one place: the game shows one of them.
**Which motions:** fighter n (0-41) has model n, own motions n + 4 and team motions n + 49 (up to 27); file 0 is shared by all. Checked against the packs in `YPLPACK.AFS`.
**Clip:** two addresses, steps and events. Step, 8 bytes: pose, ticks (low 6 bits), end flag (top 2). Pose, 126 bytes: way since the last step (x, y, z) and hips since the last step (x, y, z), both in 1/16 cm and to be **added up**;
then 19 turns (x, y, z; 4096 = full circle), each **as it is**, applied Z * Y * X. Their order: torso, chest, neck, head, shoulder, upper arm, forearm, hand (left, right), hips, thigh, shin, foot (left, right).
Table of the model in that order: 2, 1, 16, 0, 17, 4, 5, 6, 18, 7, 8, 9, 3, 10, 11, 12, 13, 14, 15. The torso does **not** follow the turn of the hips.
Proof: with this order a planted foot stays within 1 cm in over half of all steps, with any other in 5 to 28 %.
**Textures:** 8 files per fighter in `XPLTEX.AFS` (n * 8 onward), the last six are the size of a full set; `0x301` = compressed (VQ) RGB565, `0x302` = compressed ARGB4444, `0x300` = compressed ARGB1555 (stages only).
**Time:** 60 ticks a second. A pose is reached after its **own** ticks; the first pose is where the clip starts. End flag 1 = stays, 2 = another clip follows (its address stands in place of the pose).
**Clip numbers:** table 0-9 and place: number 103 = second table, third entry. A state writes 1000 + number for the fighter's own file. Numbers nothing uses point at one filler at the end of the file.

## Moves (in `1ST_READ.BIN`)
**Record of fighter n:** address at `0x183C80` + 4 * n. Its values: +4 commands, +16 hits. Checked by clip numbers: with its own motion file each record's clips all exist (0 or 1 wrong of about 35), with others 3 to 14 don't.

| Structure | Size | Fields used |
|---|---|---|
| Command, cancel | 0x38 | u16 priority; +8 input; +12 kind, for a cancel also first tick and how many; +16 conditions (bits 0-3 own stance: standing, crouching, air, down; bit 29 one level of the gauge); +0x1c state. 0xffff ends the list |
| State | 0x18 | u16 clip, i8 blend, u8 tick to start from, i16 hit (0 or less: none), u16 stance, u16 speed, u16; u32 code, u32 its argument, u32 cancels |
| Hit | 0x18 | first tick, ticks, damage, reaction, stun, guard (0x80 only standing, 0x40 only crouching), 0, i8 lift, angle, height ...; the rest is written out raw |
| Chain attack (Zaki) | 0x14 | at `0x17DD50`; first u16 = number in her hit list, 0 = no hit. Which one: in the state's argument (tick * 256 + attack) or in the code |
| Throw script | 8 | i16 tick, i16 value, u32 what; damage = what 0xff000001 or 5. Reached from the argument of a state whose code is 0xff000005: victim's state, 0, 0, script |

**Input value:** top byte 0xff = buttons and direction: 0x200 P1, 0x100 P2, 0x40 K1, 0x20 K2; 0x1000 down, 0x400 forward, 0x800 back. Else the address of a motion: u16 count, 6 bytes, directions, buttons last.
**Start-up** = hit's first tick + blend - start. Both fighters' jabs come out at 9 and 10.
**Special moves** run their later clips from code (SH-4). `pj_moves.py` lists the calls: `0x9A606` play a clip, `0x9A9BE` use a hit, `0x7367C` send out the chain, `0x16B20` voice. Their **order in time is not read**: check multi-part specials by hand.

## Export
`python games/project_justice/tools/pj_extract.py "<...(Track 3).bin>" 22 01_extract/raw/project_justice/zaki` writes models in six colours, skeleton, clips, textures and `moves.json`.
For another fighter first sort the extra parts (from number 19 on: hands, faces, coat) into `EXTRA` and `SPARE` at the top of the tool.
Ours, not the game's: Zaki's coat flaps follow the leading thigh, because the game moves them by code.

**Clips every fighter has:** own_1001 standing, own_1002 crouching (both loop), common_0101 / 0102 walk forward / back, 0103 / 0104 dash, 0105 run. Forward is +y of the root.
**Into the engine:** `python games/project_justice/tools/pj_table.py zaki` writes the first move table; then the usual steps of `_shared/new_character.md`.

**Checked against players' move lists** (SuperCombo wiki, Zaki and Powered Akira, saved by the user in `Reference Material/Project Justice/`): start-up is the same in 24 of 26 normals. The two others are Zaki's chain attacks: standing heavy
punch 17 here, 14 there; d/f+2 15 here, 17 there. Their guard differs too (we read "standing only", players say both), so the chain records are laid out differently from normal hits: to decode. `pj_table.py` uses "any" for them.
The guard of the others agrees. The wiki's damage is the disc's divided by 0.7 and rounded (3 = 4, 7 = 10, 10 = 14, 13 = 19): the points shown in practice mode. A fan FAQ (Neoseeker 36175) says they are not percent of the life bar; its full length is still unknown.
Throws in the same points: Zaki front 27, back 42, crouching 35, air 32; Powered Akira front 32, back 30, crouching 35, air 37. Zaki's fan specials get stronger when heavy punch is held, up to 8 turns.
Two of Zaki's launchers do more than one hit there (d/f+2: 17, d/f+4: 10); our table has only the first (8 and 2).
Rules from the wiki's system page: getting hit out of a Tardy Counter costs about 1.25 times the damage; falling to the ground 1 to 3 points; chip damage can't kill; getting hit fills the gauge more than hitting.

**From the US manual** (scan at archive.org, collection SEGADreamcastManuals_201812; hard to read) and the wiki's HUD page: no number for the health. Damage is an option, default level 2, so measure at 2.
The gauge fills by attacking and by blocking; a match starts with 3 bars, 5 is the most. Costs: Team Up 2 bars, Team Up counter 1, Triple Team Up needs 5 and does more damage the more you press.
The start values of the gauge and the number of "Defensive Falls" can be set per player. Best of three; at time-up the higher health wins.

**Hinata** is fighter 1, her second costume fighter 39 (six colours each). Extracted as models and pictures only, not as a fighter. Her skirt is one piece: fixed to the pelvis, the thighs poke through in most poses, so a fighter needs a bending skirt.
**Drawn art:** `XPLTEX.AFS` files 8n and 8n+1 are 256 px sheets with fighter n's name (ARGB1555, twisted, upside down; only Hinata's looked at). `VSDEMO.AFS` has portraits: 3+n (128 px) and 33+n (256 px, side view), ARGB4444, a few in another colour format.

**Not done:** full health and the damage curve, hand and face changes during a move (in the events), sizes of the hits, a comparison with the running game.

## Sounds
`YPLPACK.AFS` file n = fighter n's sound pack, Capcom's `DTPK`. Word 11 of the header: list of voice numbers (6 bytes each, `c0 df`, then the program); word 12: programs (0x40 bytes: own number, 0x80, sample); word 15:
sample table (count - 1, then 16 bytes each: 0x03 and 24-bit address, 8 bytes, length in bytes). Samples are 4-bit Yamaha ADPCM, low half first, 22050 Hz (judged by the spectrum). `pj_sound.py` writes the .wav files.
Numbers: 0 2 4 = light, middle, strong shout, 5 7 9 pain, 10 knockout, 11-22 specials and supers (called from their code), 29-31 and 32-34 before and after a fight. The meaning of 0-10 and 29-34 is **judged by length and place, not heard**.

## Specials in program code, read 28 December 2026
In every special's routine `@(640)` is the clip's frame, `@(5)` its stage. Zaki's fan (chain attack k at frame f of the clip): 236P 8 at 9, 623P 9 at 8, 214P 11 at 16; heavy ones play clip 1112 (27 frames, held = charged) first.
Checked against the wiki's start-up: 17, 16, 24 and 45, 44, 52 frames. Her 23623P is a grab along the chain (chain attack 5, then clips 1134, 1128, 1131). Damage of code-made hits: the wiki's life points / 1.5. Charging the heavy fan attacks is not built.

## Stages (`WGAME.AFS` 12-21)
A packed table first: address of the texture list, number of shapes, their addresses (same shape format as the fighters, 1 unit = 1 cm). The textures follow **unpacked** at the next multiple of 32768 that holds data.
12 hangar, 13 schoolyard, 14 railway at night, 15 Japanese garden at sunset, 16 fairground, 17 building site with truck, 18 stadium, 19 academy with cherry trees, 20 classroom, 21 dark factory (names are ours, from the pictures).
`python tools/pj_stage.py "<...(Track 3).bin>" 01_extract/raw/project_justice/stages` writes a GLB and a folder of textures each. Floors are partly missing: the program draws them from pieces.
`tools/pj_roof_pictures.py` puts our SchoolRoof's pictures together from them (the fence is drawn: the game's mesh is so fine that it flickers).

## Fighters as onlookers
`python tools/pj_spectator.py "<...(Track 3).bin>" 0 <pj_extract folder>/clips batsu_rigged.glb cheer_loop=own_1005:0-182` = one GLB with skeleton and motions, 60 frames a second.
Used: Batsu (0) `own_1005`, 0-182, wipes his nose and pumps his fist. Hinata (1) `own_1004`, 60-130, jumps; blue shorts are ours. A fighter with coat flaps (Zaki) is not supported yet.
