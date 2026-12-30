# Street Fighter IV fighter research

Sources checked 2026-12-30. This is a documentation and source review. No game files or exports were tested.

## Extraction status

The [route card](route.json) names the extractor's proposed starting file.
Matching the extension cannot establish the edition or a working export.
Record the patch, costume and companion files with a Blender check of the
weighted rest pose and one idle on the same skeleton. Whether that pair
imports correctly is unknown. This check would leave move data unverified.

## Which release and fighter?

Start with **Ultra Street Fighter IV on Windows PC** if available. Record the installed edition, patch, selected character version, costume and install path before comparing data. All are unknown locally. The model tool names Super and Ultra. Its description does not establish support for original SFIV or console packages.

[System mechanics](system_mechanics.md) lists the rules to verify, build mapping and open points for the selected release.

For a one-on-one fighter with a 3D rig, keep the six attacks LP/MP/HP and LK/MK/HK ([notation and GPL-2.0 dataset](https://github.com/jpgnotgif/usf4-frame-data)). Choose **Ryu** for a smaller first multi-hit test after the four basic clips. The [Ryu table](https://github.com/jpgnotgif/usf4-frame-data/blob/master/usf4/csv/ryu.csv) splits hard punch Shoryuken into two damage entries. The [Ken table](https://github.com/jpgnotgif/usf4-frame-data/blob/master/usf4/csv/ken.csv) lists three and flags cancels on the first two hits. Ken is a useful first choice if testing those cancels and Target Combo 1 is the priority. Neither table proves a rig exports better. The owner chooses.

## What the tools read

| Local input | Reader and evidence | Remaining work |
|---|---|---|
| Model under `battle/chara`, mesh and rig in `.emo` | [Barnacle USF4 Character Extractor](https://github.com/Barnacle/USF4-Character-Extractor) ([MIT](https://github.com/Barnacle/USF4-Character-Extractor/blob/master/LICENSE)) exports rigged SMD | Check weights, bind pose, costume parts and scale in Blender. |
| Adjacent `.ema` motion banks | [Extractor Blender guide](https://github.com/Barnacle/USF4-Character-Extractor/wiki/Exporting-models-and-animations-to-Blender) exports animation SMD | Exclude camera clips. Verify skeleton match, fingers, face and root travel per clip. |
| `_01.col.emb` or `.obj.emb` | [Extractor file selection](https://github.com/Barnacle/USF4-Character-Extractor/blob/master/main/main.h) and README document texture lookup and DDS output | Check each palette and rebuild materials. Shader equivalence and sound banks are unknown. |
| BAC action scripts and BCM commands | [SSF4AE RainbowLib](https://github.com/dantarion/ssf4ae-tools/tree/master/RainbowTool/RainbowLib) has [BAC](https://github.com/dantarion/ssf4ae-tools/tree/master/RainbowTool/RainbowLib/BAC) animation, hitbox, hurtbox and cancel commands and [BCM](https://github.com/dantarion/ssf4ae-tools/tree/master/RainbowTool/RainbowLib/BCM) motions, charge, moves and cancel lists | Arcade Edition research lead only. No licence identified. Do not vendor. Ultra compatibility, file locations, complete damage semantics and paired throw mapping unverified. |
| Ultra CSV or JSON tables above | Read CSV in a spreadsheet for timing, damage, stun, meter and cancel hints | Patch and startup convention unverified. No per-frame box coordinates or complete input windows in those CSVs. |

## By hand

1. Use only readable files from an owned installation. Keep originals unchanged and exports private. Stop at protected or missing inputs; any authorized access step remains local to the owner's setup.
2. Open the EMO with EMA and texture companions present. Export the rig and one idle first. Import both with an SMD importer as in the guide. If bones disagree, test the guide's Replace skeleton option and recheck the rest pose. Record import settings. Determine axes, handedness, units and travel bone by comparing stance height and a forward walk against gameplay. These values are unknown.
3. Repeat for walk, jab and launcher. **Output conventions** use 60 fps for normalized clips and [one-based inclusive frames](../../_shared/spec_format.md) for specs. The installed patch, native frame rate and table startup convention remain unknown. Save a Blender-readable weighted model, convert DDS to PNG and sample transforms into one JSON per clip per [normalization](../../02_normalize/CONTRACT.md). The [manifest tool](../../01_extract/build_manifest.py) targets FModel exports. Its coverage of these files is unknown. There is no dedicated EMO/EMA, SMD motion or BAC/BCM converter here. A new reader or manual transcription is required.
4. Record the first input, first and last active frames, recovery and first actionable frame separately from hitstop. Compare hit, block and whiff. Verify health, native timing, Focus cancels, meter and both throw participants on the selected build before encoding them. Leave unresolved values null. Run the [two-attack editor test](../../_shared/new_character.md) before expanding costumes or moves.
