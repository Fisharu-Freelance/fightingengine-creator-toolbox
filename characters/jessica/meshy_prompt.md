# Jessica: prompt for Meshy
Fill in the part between the two lines, then paste everything below "PROMPT" into the chat of Meshy's agent. An empty line means: use the default in brackets.

## PROMPT
Create a game-ready 3D character for a fighting game: Jessica, an original adult woman, about 30, a very muscular rushdown fighter.

=== MY LOOK (filled in by me) ===
Face and expression: ____ (default: strong jaw, confident grin)
Hair: long, red, tied up. Details: ____ (default: high ponytail to the shoulder blades, deep red, loose strands at the front)
Build: muscular. Details: ____ (default: broad shoulders and back, strong arms and thighs, athletic waist)
Skin, scars, tattoos: ____ (default: light tan, no tattoos)
Jacket or top: ____ (default: short white bomber jacket, black trim, sleeves rolled up, black athletic top)
Trousers: ____ (default: high-waisted dark red fight trousers, white side stripe, belt)
Hands: ____ (default: wrapped fists, black fingerless gloves)
Shoes: ____ (default: heavy black boots)
Main colours: ____ (default: white, black, dark red)
Emblem on the back: ____ (default: an anchor with a flame)
Art style: ____ (default: stylised realism, crisp painted folds and muscles, 1990s arcade fighter)
Please avoid: ____
=== END OF MY LOOK ===

ORIGINAL DESIGN. The mood is 1990s King of Fighters street style. Do not copy the face, costume, emblem or colour set of any existing character. No logos, no text, no brand names. Practical fighting clothes that stay in place in high kicks.

STEP 1, PICTURES FIRST. Make three different concept pictures, full body, front view, plain grey background. Stop and let me choose. Then make front, side, back and face pictures of the chosen one, all in the same A pose. Don't start the 3D model before I say yes.

STEP 2, MODEL. Build it from the chosen pictures:
- Height 1.84 m without the hair above the head. Units in metres, feet on the floor at 0, centred, facing +Z, Y up.
- A pose: arms 40 degrees away from the body, legs slightly apart, palms facing the body, fingers separate and slightly bent, mouth closed, eyes open.
- 20,000 to 30,000 triangles, evenly spread. At least 3 rings of edges at shoulders, elbows, wrists, hips, knees and ankles, so that high kicks and deep crouches bend cleanly.
- Both sides the same shape, except hair and emblem. No holes, no floating pieces, no base, no weapon, no props.
- Separate meshes with these names: body, hair, jacket. The ponytail must not be joined to the back or the jacket; leave at least 2 cm between them.
- Jacket short, ending at the waist. Trousers close to the leg. Nothing that hangs over hips or knees.

STEP 3, TEXTURE.
- One 2048 x 2048 sheet for everything, PNG: base colour, normal, roughness, metallic.
- Base colour without baked light or strong shadows. Muscles, folds and seams painted lightly.
- Hair as solid shapes, no transparent cards.
- Seams not on the face or the front of the body.

STEP 4, SKELETON.
- Humanoid, one bone each: root, pelvis, spine, chest, neck, head; left and right: shoulder, upper arm, forearm, hand, thigh, shin, foot, toe. Finger bones: at least thumb, index and one for the other three.
- Clear names with L_ and R_.
- Extra bones: ponytail_1 to ponytail_6 in a chain under head; jacket_front_L, jacket_front_R, jacket_back under chest.
- At most 4 weights a vertex. Rest pose = the A pose. Scale 1, no rotation left on the root.
- Test with an idle, a deep crouch, a high kick and an uppercut. Shoulders, hips and knees must not collapse, and the arms must not go through the chest.

STEP 5, SAVE in the project folder:
- jessica.glb (with skeleton, no animation), jessica_rest.glb (without skeleton)
- textures/ with the PNG files
- views/ with front, side, back and face of the finished model
- NOTES.md: height, number of triangles and bones, bone names, credits used, anything that didn't work
Tell me the credits before each big step and wait for my yes. Don't publish anything to the Meshy community.

## Short version for the normal text box
For Text to 3D or the picture generator; add your look at the place in brackets.

> Full-body original fighting game character, adult muscular woman, about 30, broad shoulders, strong arms and thighs, long red hair tied in a high ponytail, confident grin, [YOUR LOOK], 1990s arcade street-fighter fashion, practical fighting clothes, fingerless gloves, boots, stylised realism, A pose, arms away from body, separate fingers, plain background, no weapon, no logo, no text

Settings: A pose on, symmetry on, 30,000 triangles, PBR textures on.

## Afterwards
Copy the results to `01_extract/raw/jessica/`. That folder stays on this PC until the license is decided. Check in Meshy that your plan leaves the ownership to you before passing her on (plan.md, section 4).
