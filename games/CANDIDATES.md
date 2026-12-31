# Games to import next

State: 28 December 2026, from web pages and the projects' own descriptions. **Nothing here has been run or tested.** Only highly acclaimed games and cult classics (user's choice).
The user has physical discs. Ask which ones, and the region: every converter below reads one exact release, mostly the US one.

Most converters are by [openkumite](https://github.com/openkumite), open source (MIT unless noted), weeks old and hardly used by others. They read your own disc and write standard glTF models.
Read their code before running it, and compare a few moves with the running game.

## Next characters (user, 28 December 2026)
After QA 3 and the ones already started. In the user's order:

| # | Character | What we have for it | First step |
|---|---|---|---|
| 1 | Steve (Tekken 7) | Paul's rules and tools for Tekken 8; whether they read Tekken 7's files is not checked. His stances have no example here yet | look at the installed game's files |
| 2 | Another Bloody Roar Extreme character (which one: user) | Alice's tools read the same disc: cheapest of the five | user picks |
| 3 | A Street Fighter 4 character, probably Ryu or Ken | nothing yet; real 3D models and motions | which version is installed |
| 4 | An sfIII character (which one: user) | the way from sprites to 3D: Terry (2D rules), Donald (key points on sprites bend a 3D body, the original's hit boxes), Skullomania | sprites, frame data and boxes out of the user's copy |
| 5 | Hugo (Street Fighter), some form of him | he is in 3rd Strike (sprites) and Street Fighter X Tekken (3D) | user picks the form |

Also installed or available: Guilty Gear XX, Xrd and Strive (3D poses to compare with).

## Local sources

Your own list of local game sources is private. Keep it in `games/LOCAL_SOURCES.md`, which this repository ignores.

## What decides
Models can be read in all of these. The question is **move data** (frames, damage, hit areas, commands): with it a fighter is copied, without it every move is measured by hand.

| # | Game (release) | Standing | Models, motions | Move data | Tool |
|---|---|---|---|---|---|
| 1 | Virtua Fighter 4 Evolution (PS2, US) | Metacritic 93 | yes | **yes:** frames, damage, levels, commands, reactions | [ok_vf4_converter](https://github.com/openkumite/ok_vf4_converter) |
| 2 | Tekken 3 (PS1, US) | Metacritic 96 | yes | **yes** by the [Tekken3Remake](https://github.com/n0madic/Tekken3Remake/blob/master/docs/research/README.md) notes | [ok_tekken3_converter](https://github.com/openkumite/ok_tekken3_converter) |
| 3 | Tekken Tag Tournament (PS2, US v2.00) | acclaimed, score not checked | yes, 4,231 motions | **probably:** the page lists 7,351 moves and hit records, but also names them under "not done" | [ok_tekken_tag_converter](https://github.com/openkumite/ok_tekken_tag_converter) |
| 4 | Rival Schools (PS1, US, disc 1) | cult classic | yes, 24 fighters | **mostly:** hits and damage; missing for projectiles and 19 throws | [ok_rival_schools_converter](https://github.com/openkumite/ok_rival_schools_converter) |
| 5 | Soulcalibur (Dreamcast, US) | acclaimed, score not checked | yes, 6,304 motions | started: basic strikes only | [ok_soulcalibur_dc_converter](https://github.com/Hatdagger/ok_soulcalibur_dc_converter), other author, licence unclear |
| 6 | Dead or Alive 2 Hardcore (PS2, US or Japan) | acclaimed, score not checked | yes, 230-300 moves each | the project says "move data", extent not checked | [ok_doa2_converter](https://github.com/openkumite/ok_doa2_converter) |
| 7 | Tobal 2 (PS1, Japan) | GameRankings 87, Japan only | yes, 200 move banks | body and strike spheres, reactions; the rest not checked | [ok_tobal2_converter](https://github.com/openkumite/ok_tobal2_converter) |
| 8 | Soulcalibur II (PS2, US) | acclaimed, score not checked | yes | tables kept, meaning not checked | [ok_soulcalibur2_converter](https://github.com/openkumite/ok_soulcalibur2_converter), licence MIT |

**Later, move data missing:** Bushido Blade 2 (also one-hit kills instead of a life bar), Ehrgeiz, Tekken 5, Last Bronx, Mortal Kombat: Deception.
**No reader for models and motions found:** Power Stone 2 (only a [code project](https://github.com/Subarasheese/powerstone2-decomp)).

## Already owned
| Game | State |
|---|---|
| KOF: Maximum Impact, other fighters | **cheapest next fighter:** Terry's tools read the same disc |
| Bloody Roar Extreme, other fighters | second cheapest: Alice's tools |
| **Project Justice** (Dreamcast, Europe) | cult classic; **the disc is readable:** models with skeleton, motions, hits and move names found ([format.md](project_justice/format.md)). The first Rival Schools isn't needed |
| Def Jam: Fight for NY (PS2) | cult favourite; an importer exists for motions of the PSP version only |
| God Hand (PS2) | cult classic; [models export](https://github.com/anasrar/chihuahua), motions still to do there |
| JoJo's Bizarre Adventure: All-Star Battle R (PC) | models, textures and motions of a fighter come out (28 December 2026, own copy, private use). The files are scrambled, so reader and results stay out of this repository; the modding community's CriPakTools describes the packages. Move data not looked at |
| Tekken Tag Tournament 2 | encrypted data; investigate a user-authorized local extraction path |

## Advice
Order: 1. Virtua Fighter 4 Evolution or Tekken 3, whichever disc is there (complete move data; Tekken 3 also shares many rules with Paul). 2. Rival Schools. 3. Soulcalibur, once its move data is finished.
First test for any of them: one fighter, two moves, damage and frames compared with the running game (`_shared/new_character.md`).

## Which fighters: filling the roster's gaps
From Virtua Fighter 4 Evolution, Rival Schools and Soulcalibur 1 (user's choice). Proposal, not decided.

**We have:** Paul (hard single hits, sway), Alice (fast pressure, transforms), Terry (2D specials). Coming: Skullomania (2D and 3D mixed), Donald (projectiles, traps).
**Missing:** grappler, counter fighter, stance fighter, long reach, a body or style that breaks the usual rules, heavyweight. Alice is also the only woman.

| # | Fighter | Gap | Why this one | Data | Hard part |
|---|---|---|---|---|---|
| 1 | **Wolf** (VF4) | grappler | pro wrestler; wins by throws, no one else here does | complete, with throw damage and escapes | paired motions of thrower and victim for many body sizes |
| 2 | **Aoi** (VF4) | counter fighter | aiki ju-jutsu: catches punches and kicks; second woman | complete, reversals read from the running game | one counter motion per attack height, played on every opponent |
| 3 | **Lei-Fei** (VF4) | stances | several stances with their own moves | complete, stance changes included | many moves, long input table |
| 4 | **Kilik** (Soulcalibur) | long reach | staff; keeps others away with normal moves instead of fireballs | basic strikes only so far | first weapon in the engine; needs a fairness rule for reach |
| 5 | **Voldo** (Soulcalibur) | rule breaker | attacks with his back turned | basic strikes only so far | back-turned states, guard direction |
| 6 | **Gan** (Rival Schools) | heavyweight | sumo wrestler, big body | hits and damage, but 19 throws in the game lack damage | big body: hit areas and throws |

**Runners-up:** Shun Di (VF4, drunken style; for Lei-Fei's place), Ivy (Soulcalibur, longest reach, but the sword turns into a whip: hardest to build), Shoma (Rival Schools, baseball gear; more fun than gap),
Goh (VF4, judo; for Wolf's place).
**Left out because we have it already:** Akira and Jacky (strikers like Paul), Batsu and Kyosuke (fireball fighters like Terry).
The styles of Wolf, Lei-Fei and Gan beyond one line come from general knowledge, not checked move by move.

**Order:** Wolf, Aoi, Lei-Fei: one disc, one set of tools, complete data. Then Kilik as the test for weapons. Voldo and Gan last.

## Fighters from Project Justice (owned)
Looked at on the disc itself, 28 December 2026. Styles come from the models and the game's own move names; not yet seen in motion.

| # | Fighter | Gap | Seen on the disc | Hard part |
|---|---|---|---|---|
| 1 | **Zaki** | long reach; second woman | chain moves (Hakai, Dokuhebi and Kuuha no Tessa) | the chain: needs its own bones or an effect. Extracted |
| 2 | **Powered Akira** | stances | in the data **one** stance (214P) with four follow-ups, one per button; the program also names Wind, Dragon, Lightning, Rock Breaker and Front | small: extracted |
| 3 | **Gan** | heavyweight, throws | by far the widest body; Giant Storm, Giant Cyclone, Concrete Smash | size: hit areas and throws |
| 4 | **Momo** | rule breaker, comic | tennis: Whale Serve, Rocket Racket, Giant Swing | ball as a projectile |
| 5 | **Kurow** | weapon | long blade claws on both hands | reach against unarmed fighters |

**Also possible:** Nagare (swimmer: Breaststroke Kick, Underwater Dash), Hyo (sword: Iai Giri, Juumonji Giri), Yurika (violin).
**Changes above:** Zaki can take Kilik's place, Powered Akira Lei-Fei's, and Gan comes from this disc instead of the first game. Wolf and Aoi stay: nobody here replaces a full grappler or a counter fighter.
