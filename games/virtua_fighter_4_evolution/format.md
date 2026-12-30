# Virtua Fighter 4 Evolution (PS2, USA, SLUS-20616)

Read so far (28 December 2026): the disc. Nothing is protected: the `.CVM` files are plain ISO volumes. 5749 files; `python games/virtua_fighter_4_evolution/tools/vf4_disc.py "<game>.iso" [TEXT] [--to FOLDER]`.

| Path in `VF4FILES.CVM` | Probably (by name; contents not read yet) |
|---|---|
| `CH_<name>/CH_*.MRG_GZ` | bodies: WOL Wolf, AOI Aoi, BOZ Lei-Fei; packed |
| `CH_<name>/*_ATAM_*`, `*_FACE_*`, `*_JOHA_*` | head and hair, face, upper body items |
| `MOTMRG_<name>.MRG`, `MOTHEAD_CMN.BIN` | motions: WLF Wolf, AOI Aoi, LEI Lei-Fei |
| `OTHER/CMTRCC_<name>.BIN` | unknown; one per fighter |

## CT-017 shared extraction checklist

Run `python pipeline.py route virtua_fighter_4_evolution` from the repository
root. Expect a partial plan and exit 1. The planner blocks fighter import.
The following checks separate inventory evidence from decoder evidence.

1. Check the release independently. Compare the full, unfiltered listing
   with the recorded count above. Look under `VF4FILES.CVM:/` for the
   following names. A count alone cannot identify the release.

   | Intake | Body candidate | Motion candidate |
   |---|---|---|
   | [Wolf](../../characters/wolf/intake.md) | `CH_WOL/CH_*.MRG_GZ` | `MOTMRG_WLF.MRG` |
   | [Aoi](../../characters/aoi/intake.md) | `CH_AOI/CH_*.MRG_GZ` | `MOTMRG_AOI.MRG` |
   | [Lei-Fei](../../characters/lei_fei/intake.md) | `CH_BOZ/CH_*.MRG_GZ` | `MOTMRG_LEI.MRG` |

   Check for `MOTHEAD_CMN.BIN` separately. TEXT filters by case-insensitive
   substring, so use e.g. `CH_BOZ/` without a wildcard. Stop on a mismatch.
   Even on a match, `Disc.read` only reads a file extent. `--to` copies
   those bytes unchanged. No fighter export follows from this listing.
2. Before implementing unpacking, obtain a documented specification or
   independently verified examples for each suffix. Establish whether a
   wrapper exists, its boundaries, compression method and output length
   checks. The suffix alone cannot establish gzip or a shared layout.
3. Establish how members are located and delimited, including byte order,
   offset base, lengths and padding. Require synthetic examples with known
   member bytes and rejection tests for truncated and out-of-range records.
4. Before promoting the route, verify costume parts, textures, weighted
   mesh and skeleton together. Match a motion to that rig and verify bone
   order, timing and root movement. Account for audio and review the
   [stage 1 manifest and missing report](../../01_extract/CONTRACT.md).
   Record evidence separately for each fighter. Keep source files private.

Run `python -B -m unittest discover -s 07_test/tools -p test_routes.py -v`
for a synthetic check of the planner, nested listing and unchanged copy.
The test supplies arbitrary bytes and exercises no MRG interpretation.

## Rules from the US manual
Pages as pictures: `01_extract/raw/virtua_fighter_4_evolution/manual/p00.jpg` to `p55.jpg` (picture number = page + 1). Complete move lists: Wolf p29-30, Aoi p43-44, Lei-Fei p45-46. It names no anti-air and gives no damage, frames or health number.

| Rule | How |
|---|---|
| Buttons | P, K, G; guard is a button |
| Dash, crouch dash, run | tap f,f or b,b; tap df,df or db,db; f then hold f |
| Jump | hold up with P or K: jumps come with an attack |
| Evade | tap up or down; P+K+G during it = the fighter's own counterattack |
| Throw, escape | P+G; escape with P+G plus the throw's last direction |
| Reversal (some fighters) | b+P+K high, df+P+K mid, d+P+K low; exact limb matters for Aoi |
| Deflect (some fighters) | the attacker staggers |
| Stagger | shake out with directions and buttons |
| Recovery | P+K+G just before landing |
| Getting up | P or G faster; K mid and d+K low rising attack |
| Down attack | u+P, more per fighter |
| Turned away | G or a direction turns round quickly |
| Charge | hold the last button |
| Walls | many can break; ring out through the gap; extra damage against a wall |
| Round | K.O., ring out, or more health at time-up |

| Fighter | Style | Height, weight | To plan for |
|---|---|---|---|
| Wolf | pro wrestling | 181 cm, 101 kg | about 25 throws (also against crouching, from the side, from behind), Reject Wall, catch from evade |
| Aoi | aiki ju-jutsu | 162 cm, 46 kg | reversals by limb, stance Tenchi In'you, throw chains with further inputs |
| Lei-Fei | Shaolin | 175 cm, 63 kg | five stances that flow into each other: Hai Shiki, Bokutai, Dokuritsu, Nehan, Koko |

The practice mode shows damage per hit and combo, frames of the move and the escape command: the best source for checks against the running game.

Next: the MRG container and its packing, then model and skeleton, motions, move data (perhaps in the program `SLUS_206.16`).
