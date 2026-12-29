"""The designs of our own stages: what stands where, how big it is, and the text for the 3D generator (Meshy).

Read by build_stage.py. Metres; x = right, y = away from the camera, z = up; the fight starts at 0, 0.
asset(name, (width, depth, height), triangles, text, sketch, places, glow)
  sketch  simple bodies that stand in until <name>.glb exists: ("b", x, y, z, w, d, h, colour) box standing on z,
          ("c", x, y, z, radius, height, colour, top radius) cylinder or cone, ("s", x, y, z, radius, colour) ball
  places  (x, y, z, turned by degrees, size); turned 0 = its front looks at the camera
  glow    0-3: how strongly its own colours shine (neon, windows)
image(name, size, text) = a flat picture from a picture generator, not from Meshy
"""
TAIL = (" Single isolated object, centered, no ground, no background, no people, no readable text or logos. Front faces the viewer, "
        "back and sides fully modeled. Clean solid shapes, no loose floating parts, readable from 8 meters. Realistic stylized 3D fighting game look.")


def asset(name, size, triangles, text, sketch, places, glow=0, tint=None):
    text += TAIL
    assert len(text) <= 800, (name, len(text))                    # Meshy's limit
    return dict(name=name, size=size, triangles=triangles, text=text, sketch=sketch, places=places, glow=glow, tint=tint)


PERSON = (" Full body, standing in A-pose with arms away from the body, legs slightly apart, hands empty, face visible and looking straight ahead. "
          "One character, no weapon, no loose long cloth, no base, no background, no text. Realistic stylized 3D fighting game look.")


def person(name, height, text, motion, places):
    """An animated onlooker: made, rigged and animated in Meshy, exported as one GLB with skin. places: (x, y, z, turned by degrees)"""
    text += PERSON
    assert len(text) <= 800, name
    return dict(name=name, height=height, text=text, motion=motion, places=places)


def image(name, size, text, clear=False):
    return dict(name=name, size=size, text=text, clear=clear)


def row(xs, y, turn=0, z=0, s=1):
    return [(x, y, z, turn, s) for x in xs]


SKY = " Seamless 360 degree panorama: left and right edges match. Horizon exactly at one quarter of the height from the bottom. No ground objects in front, no people, no text."
FLOOR = " Seamless tileable texture, seen straight from above, even light without shadows, no perspective, no text."
STAGES = {}

# ------------------------------------------------------------------ 1
STAGES["NeonAlley"] = dict(
    title="Neon Rain Alley", inspired="the back streets of Street Fighter and Final Fight",
    idea="An alley between two shopfronts, wet asphalt full of pink and cyan light. A wire fence at the right end breaks; behind it lies a loading yard.",
    arena=dict(left=-7, right=7, half=4.5, fence="fence", second=(13, 4.5, 0)), light="Neon", background=(0.03, 0.02, 0.07), fog=((0.09, 0.05, 0.16), 14, 180),
    points=[((-4.5, 3.9, 2.6), (3.0, 0.25, 1.5), 7), ((1.5, 3.9, 3.0), (0.2, 2.0, 3.0), 7), ((5.5, 3.9, 2.4), (3.0, 1.2, 0.2), 6), ((-2, -4.1, 3.2), (0.5, 0.5, 2.6), 7), ((10.5, 0, 3.5), (1.6, 1.7, 2.0), 8)],
    particles="rain", floor="wet_asphalt", second_floor="wet_asphalt", sky="neon_sky", flicker="sign_tall",
    people=[person("noodle_cook", 1.7, "Middle-aged noodle cook with rolled-up white shirt, dark apron and a towel tied around the head.", "calm idle, arms crossed or looking around", [(2.2, 4.65, 0, -10)])],
    assets=[
        asset("shopfront_a", (7.0, 1.6, 7.0), 9000, "Two-storey Asian city building front for a night alley: closed rolling shutter, narrow door, small balcony with laundry pole, air conditioners, pipes and cables on stained concrete and tiles. Flat back.",
              [("b", 0, .3, 0, 7, 1, 7, "#3b3a46"), ("b", -1.6, -.25, 0, 2.8, .1, 2.6, "#6b7280"), ("b", 1.8, -.25, 0, 1.1, .1, 2.2, "#7a2e2e"), ("b", .8, -.45, 3.6, 3, .6, .9, "#51505e"), ("b", -2.4, -.3, 4.2, 1.2, .1, 1.3, "#e2b75c"), ("b", 1, -.3, 4.8, 1.2, .1, 1.3, "#2b3a52")],
              [(-3.5, 5.6, 0, 0, 1), (10.5, 5.6, 0, 0, 1), (3.5, -5.9, 0, 180, 1), (-3.5, -5.9, 0, 180, 1)]),
        asset("shopfront_b", (7.0, 1.6, 6.2), 9000, "Small noodle bar building front for a night alley: wide wooden sliding doors, short cloth curtain over the entrance, red paper lanterns, wooden counter window, tiled awning, concrete upper floor with two windows. Flat back.",
              [("b", 0, .3, 0, 7, 1, 6.2, "#4a3a36"), ("b", 0, -.25, 0, 4.6, .1, 2.3, "#a86b3a"), ("b", 0, -.5, 2.6, 5.6, .7, .2, "#7f2d2d"), ("s", -2.4, -.5, 2.2, .28, "#ff5a3c"), ("s", 2.4, -.5, 2.2, .28, "#ff5a3c"), ("b", -1.6, -.25, 3.8, 1.4, .1, 1.2, "#ffd27a"), ("b", 1.6, -.25, 3.8, 1.4, .1, 1.2, "#23314a")],
              [(3.5, 5.6, 0, 0, 1), (10.5, -5.9, 0, 180, 1)]),
        asset("sign_tall", (0.9, 0.35, 3.2), 2500, "Tall vertical neon sign box on wall brackets, glowing pink tubes forming abstract geometric shapes and a stylized fish, dark metal frame, small cables.",
              [("b", 0, 0, 0, .9, .3, 3.2, "#1c1626"), ("b", 0, -.17, .2, .65, .04, 1.2, "#ff2d95"), ("c", 0, -.17, 1.9, .28, .9, "#ff7ac4")],
              [(-6.3, 4.6, 2.7, 0, 1), (.3, 4.6, 2.9, 0, 1), (7.6, 4.6, 2.6, 0, 1), (-.3, -4.9, 2.9, 180, 1)], 3),
        asset("sign_round", (1.8, 0.3, 1.8), 2500, "Round neon sign, glowing cyan ring with a simple stylized wave and moon symbol in the middle, dark metal back plate with bracket.",
              [("b", 0, .05, 0, 1.8, .15, 1.8, "#10202a"), ("b", 0, -.06, .3, 1.2, .06, 1.2, "#25e6ff")], [(-3.2, 4.7, 3.3, 0, 1), (4.2, 4.7, 4.3, 0, 1), (3.2, -5.0, 3.3, 180, 1)], 3),
        asset("vending_machine", (1.0, 0.8, 1.85), 2500, "Glowing drink vending machine, rounded corners, bright window with rows of colorful cans and bottles, coin slot, slightly scratched white and blue body.",
              [("b", 0, 0, 0, 1, .8, 1.85, "#dfe9ff"), ("b", 0, -.42, .8, .8, .04, .85, "#6fd3ff")], [(-.6, 4.95, 0, 0, 1), (.5, 4.95, 0, 0, 1), (9, 4.95, 0, 0, 1)], .5),
        asset("dumpster", (1.9, 1.1, 1.3), 2500, "Closed metal dumpster with two lids, dark green chipped paint, dents and rust, small wheels, a few flat cardboard pieces on top.",
              [("b", 0, 0, .1, 1.9, 1.1, 1, "#2f5d4a"), ("b", 0, 0, 1.1, 1.95, 1.15, .15, "#24483a")], [(-6, -5.1, 0, 180, 1), (14, 3.7, 0, 80, 1)]),
        asset("crates", (1.5, 1.1, 1.5), 2500, "Stack of five plastic bottle crates in yellow, red and blue beside two taped cardboard boxes, wet from rain, stacked tightly as one solid group.",
              [("b", -.35, 0, 0, .75, .9, .75, "#d8a32e"), ("b", .4, 0, 0, .7, .9, .75, "#b23a2f"), ("b", -.2, 0, .75, .8, .8, .7, "#8a6844")], [(6, 5.1, 0, 0, 1), (5.9, -5.1, 0, 180, 1), (13.95, -3.6, 0, 100, 1)]),
        asset("scooter", (1.8, 0.7, 1.15), 5000, "Parked delivery scooter seen from the side, retro rounded body, mint green, square delivery box on the back, side stand, both wheels solid discs.",
              [("c", -.65, 0, 0, .25, .5, "#222222"), ("c", .65, 0, 0, .25, .5, "#222222"), ("b", 0, 0, .3, 1.3, .4, .35, "#7fd6b8"), ("b", .5, 0, .65, .5, .5, .5, "#e8e8e8"), ("b", -.6, 0, .6, .15, .6, .5, "#7fd6b8")], [(-5.2, 4.9, 0, 0, 1)]),
        asset("fire_escape", (3.0, 1.2, 5.5), 6000, "Exterior steel fire escape with two platforms, solid thin railings, zigzag stairs, dark painted rusty metal, wall brackets on the back.",
              [("b", 0, 0, 2.4, 3, 1.1, .1, "#22262e"), ("b", 0, 0, 4.6, 3, 1.1, .1, "#22262e"), ("b", 0, -.52, 2.5, 3, .05, .8, "#2d333d"), ("b", 0, -.52, 4.7, 3, .05, .8, "#2d333d"), ("b", 1.3, 0, 0, .4, .8, 2.4, "#2d333d")], [(-7.65, 3.2, 0, 90, 1), (-7.65, -3.2, 0, 90, 1)]),
        asset("back_wall", (7.4, 0.9, 6.5), 5000, "End wall of a dark city alley: old brick and concrete, metal back door with a small lamp above it, electric boxes, thick pipes, torn blank paper posters. Flat back.",
              [("b", 0, .1, 0, 7.4, .7, 6.5, "#40333a"), ("b", 0, -.3, 0, 1.1, .1, 2.2, "#5b6470"), ("b", 0, -.4, 2.5, .3, .2, .15, "#ffe2a0")], [(-8.2, 0, 0, 90, 1.25)]),
        asset("delivery_truck", (5.2, 2.1, 2.9), 8000, "Small Japanese style box truck for deliveries, seen from the side, white cab, plain blue cargo box without markings, wet paint, solid wheels.",
              [("b", .8, 0, .6, 3.6, 2, 2.3, "#2b4c8c"), ("b", -1.9, 0, .5, 1.4, 1.9, 1.7, "#dcdfe6"), ("c", -1.7, 0, 0, .4, .8, "#181818"), ("c", 1.6, 0, 0, .4, .8, "#181818")], [(14.6, 0, 0, 90, 1)])],
    images=[image("wet_asphalt", (2048, 2048), "Wet dark asphalt of a city alley at night, fine cracks, a few flat shallow puddles, one worn painted line, no reflections of lights." + FLOOR),
            image("neon_sky", (4096, 2048), "Rainy night sky over a dense Asian megacity, violet and dark blue clouds lit from below, hazy skyscraper silhouettes with tiny lit windows." + SKY),
            image("fence", (1024, 1024), "Chain-link fence with a metal frame, seen exactly from the front, everything between the wires fully transparent, seamless from left to right.", True)])

# ------------------------------------------------------------------ 2
STAGES["FreightTrain"] = dict(
    title="Sunset Freight Train", inspired="the train stages of Fatal Fury and Street Fighter",
    idea="A fight on two flat cars coupled side by side while the evening plain races past. The train stands still in the engine and the land scrolls. A crate barrier at the right end breaks; behind it lies a lower car.",
    arena=dict(left=-8, right=8, half=4.5, fence="cargo_barrier", second=(15, 4.5, 0.9)), light="Sunset", background=(0.75, 0.38, 0.22), fog=((0.85, 0.48, 0.30), 45, 170),
    points=[], particles="dust", floor="deck_planks", second_floor="deck_planks", floor_edge=0.35, sky="sunset_sky", ground=("prairie-v2", -1.6, (0.0, 1.4)),
    assets=[
        asset("flatcar_side", (8.0, 0.5, 1.3), 5000, "Long side beam of a heavy railway flat car: riveted steel girder, short stake pockets, brake pipes, a step ladder, faded red paint with rust. Straight, both ends cut flat so copies join.",
              [("b", 0, 0, .7, 8, .3, .6, "#7a3427"), ("b", 0, 0, .2, 6, .2, .5, "#3a3230")] + [("b", x, -.2, .5, .15, .12, .8, "#59281f") for x in (-3, -1, 1, 3)],
              row((-4, 4), -5.05, 0, -1.3) + row((-4, 4), 5.05, 180, -1.3)),
        asset("bogie", (2.6, 2.4, 1.0), 5000, "Railway freight bogie with two axles and four solid steel wheels, heavy side frames, springs, dark greasy metal, seen from the side.",
              [("c", -.8, -.9, 0, .45, .9, "#2a2a2c"), ("c", .8, -.9, 0, .45, .9, "#2a2a2c"), ("b", 0, 0, .4, 2.4, 1.9, .35, "#3c3936")], row((-6, 6, 13.2), -2.4, 0, -1.95) + row((-6, 6, 13.2), 2.4, 0, -1.95)),
        asset("container", (6.1, 2.5, 2.6), 3500, "Shipping container, corrugated steel, weathered orange paint, closed doors on one end, rust streaks, no markings.",
              [("b", 0, 0, 0, 6.1, 2.5, 2.6, "#b5562b")] + [("b", x / 2, -1.27, .1, .12, .05, 2.4, "#94431f") for x in range(-5, 6)], [(x, y, z, 90, 1) for x, z in ((-11.6, 0), (-14.4, 0), (-14.4, 2.6), (18.6, -.9)) for y in (-3.1, 3.1)]),
        asset("cargo_tarp", (2.6, 1.6, 1.5), 3000, "Block of cargo crates covered by a dark green canvas tarp, tied down with thick ropes, heavy folds, one wooden corner visible, one solid form.",
              [("b", 0, 0, 0, 2.6, 1.6, 1.4, "#4d5a3a"), ("b", -.6, 0, 0, .06, 1.64, 1.45, "#b79a62"), ("b", .6, 0, 0, .06, 1.64, 1.45, "#b79a62")], [(-9.2, 3, 0, 90, 1), (-9.2, 0, 0, 90, 1), (-9.2, -3, 0, 90, 1), (16.2, 1.6, -.9, 90, 1), (16.2, -1.6, -.9, 90, 1)]),
        asset("cargo_barrier", (5.6, 1.0, 1.6), 4000, "Long barrier of stacked wooden cargo crates and barrels, one crate deep, weathered planks with metal corners, roped together as one solid wall.",
              [("b", x, 0, 0, 1.05, .9, 1.0 if i % 2 else 1.6, "#9a6b3c" if i % 2 else "#84582f") for i, x in enumerate((-2.2, -1.1, 0, 1.1, 2.2))], [(8.55, 2.35, 0, 90, .84), (8.55, -2.35, 0, 90, .84)]),
        asset("locomotive", (3.2, 8.0, 4.4), 12000, "Powerful heavy diesel freight locomotive with a rounded nose, seen from the front, two headlights, dark red and black, exhaust stacks, dirty metal, rail wheels.",
              [("b", 0, .5, .8, 3, 7, 2.6, "#5b1f1d"), ("b", 0, -1, 3.2, 3, 2.4, 1.1, "#2b2b30"), ("b", 0, -3.6, .6, 2.6, 1.2, 2, "#742522"), ("s", 0, -4.1, 2.9, .22, "#fff0b0")], [(-30, 0, -1.9, 90, 1)]),
        asset("tank_car", (9.0, 2.8, 3.6), 6000, "Railway tank car seen from the side, long black cylinder tank on a frame, ladder and platform on top, dusty, solid wheels.",
              [("b", 0, 0, .7, 9, 2.4, .4, "#33302e"), ("b", 0, 0, 1.1, 8.2, 2.3, 2.1, "#26262a"), ("c", 0, 0, 3.1, .5, .4, "#3a3a40")], [(-21, 0, -1.9, 0, 1), (26, 0, -1.9, 0, 1)]),
        asset("mesa", (40, 20, 14), 4000, "Wide desert mesa rock formation with a flat top and steep layered cliffs, red sandstone, low rubble slope at the foot.",
              [("c", -6, 0, 0, 12, 10, "#8c4230", 9), ("c", 9, 2, 0, 8, 14, "#7c382b", 6)], [(-50, 95, -2, 0, 1), (35, 110, -2, 25, 1.4), (100, 70, -2, 60, 1), (-60, -95, -2, 180, 1.2), (30, -110, -2, 150, 1.5), (110, -50, -2, 240, 1), (-110, 20, -2, 90, 1.2)])],
    images=[image("deck_planks", (2048, 2048), "Worn wooden planks of a railway flat car running from left to right, steel bolts, scratches, dry dust." + FLOOR),
            image("prairie-v2", (2048, 2048), "Dry golden prairie grass and dusty soil with a few small bushes, fine detail, slightly blurred from left to right as if in fast motion." + FLOOR),
            image("sunset_sky", (4096, 2048), "Huge burning orange and purple sunset sky over an endless plain, low sun, long thin clouds, far blue mountains on the horizon." + SKY)])

# ------------------------------------------------------------------ 3
def _ring(n, r0, r1, seed, z=0, s0=.8, s1=1.25, gap=None):
    """n places spread between two distances from the middle, always the same"""
    import math
    import random
    rnd, out = random.Random(seed), []
    while len(out) < n:
        a, r = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.uniform(r0 * r0, r1 * r1))
        out.append((round(r * math.cos(a), 2), round(r * math.sin(a), 2), z, rnd.randint(0, 359), round(rnd.uniform(s0, s1), 2)))
    return out


STAGES["MoonFlowers"] = dict(
    title="Flower Field under the Giant Moon", inspired="the moonlit flower field of Tekken Tag Tournament",
    idea="An endless field of pale flowers, a moon that fills a third of the sky, drifting petals. No walls: pure footwork and spacing.",
    arena=dict(left=-22, right=22, half=22), light="Moonlight", background=(0.03, 0.05, 0.12), fog=((0.10, 0.15, 0.30), 30, 260), points=[], particles="petals",
    floor="flower_carpet", floor_edge=70, sky="moon_sky", moon=dict(at=(10, 88, 25), radius=21),
    assets=[
        asset("flowers_a", (1.0, 1.0, 0.35), 900, "Low dense clump of white and pale blue wildflowers with short green leaves, round cushion shape, thick simple petals, flat bottom.",
              [("c", 0, 0, 0, .45, .16, "#2f5a48", .35)] + [("s", x, y, .22, .07, c) for x, y, c in ((-.25, -.1, "#e9f0ff"), (0, -.25, "#cfdcff"), (.25, 0, "#ffffff"), (-.05, .2, "#dfe6ff"), (.12, .05, "#f7f9ff"))],
              _ring(70, 6.5, 26, 1, s0=.7, s1=1.1), tint=(.42, .55, .85)),
        asset("flowers_b", (1.2, 1.2, 0.6), 1200, "Clump of taller pink and violet cosmos-like flowers with slender but solid stems and leaves, natural round shape, flat bottom.",
              [("c", 0, 0, 0, .5, .3, "#2c5140", .3)] + [("s", x, y, .45, .09, c) for x, y, c in ((-.3, 0, "#d58be0"), (.05, -.3, "#f0a6cf"), (.3, .1, "#b98cf0"), (0, .25, "#e6b3ea"))], _ring(60, 9, 30, 2), tint=(.55, .55, .9)),
        asset("ruin_arch", (5.0, 1.6, 5.5), 7000, "Broken ancient stone arch, one side collapsed, weathered pale stone blocks with moss and small vines, solid heavy base.",
              [("b", -1.9, 0, 0, 1.1, 1.3, 4.6, "#8b94a8"), ("b", 1.9, 0, 0, 1.1, 1.3, 3, "#7e879c"), ("b", -.7, 0, 4.2, 3.2, 1.3, 1, "#98a1b5")], [(-14, 27, 0, 15, 1), (27, -13, 0, 260, 1)]),
        asset("stone_pillar", (1.0, 1.0, 3.2), 1500, "Single broken ancient stone column, weathered pale stone, cracked top, moss at the base.",
              [("b", 0, 0, 0, 1, 1, .4, "#7e879c"), ("c", 0, 0, .4, .36, 2.8, "#98a1b5", .32)], [(-9, 26, 0, 0, 1), (-19, 24, 0, 40, .8), (25, 8, 0, 0, 1), (-26, -9, 0, 0, .9), (8, -27, 0, 0, 1)]),
        asset("lone_tree", (7.0, 7.0, 8.0), 9000, "Lone old cherry tree with a twisted dark trunk and wide dense cloud-like crown of pale pink blossom, crown modeled as solid volumes, flat root base.",
              [("c", 0, 0, 0, .45, 4, "#3a2e35", .25), ("s", 0, 0, 5.6, 2.3, "#d9a8c8"), ("s", -1.8, .3, 4.9, 1.6, "#cf9abf"), ("s", 1.8, -.2, 5, 1.7, "#e2b6d2")], [(-26, 22, 0, 0, 1), (20, 29, 0, 80, .8), (-20, -28, 0, 200, 1), (30, -24, 0, 130, 1.1)]),
        asset("boulders", (2.6, 1.8, 1.3), 1500, "Group of three smooth weathered boulders grown into each other, pale grey stone, moss on top, flat bottom.",
              [("s", -.5, 0, .35, .75, "#78829a"), ("s", .6, .1, .25, .6, "#6c768d")], [(11, 26, 0, 0, 1), (-27, 4, 0, 60, 1.2), (28, 16, 0, 100, 1), (-6, -26, 0, 10, 1)]),
        asset("hill", (60, 25, 9), 1500, "Long gentle grassy hill range with soft rounded tops, dark blue-green, simple smooth shape, flat bottom.",
              [("c", -14, 0, 0, 18, 7, "#1f3350", 5), ("c", 12, 0, 0, 20, 9, "#1b2d48", 5)], [(-45, 78, -1, 0, 1), (50, 82, -1, 0, 1.1), (88, 0, -1, 90, 1), (-88, 0, -1, 90, 1), (0, -88, -1, 180, 1.3)])],
    images=[image("flower_carpet", (2048, 2048), "Dense carpet of tiny white, pale blue and pink flowers and dark green leaves." + FLOOR),
            image("moon_sky", (4096, 2048), "Deep blue starry night sky with soft glowing clouds near the horizon, no moon." + SKY),
            image("moon", (2048, 2048), "Full moon disc, photographic craters, pale warm white, exactly round, fills the whole picture, everything outside the disc fully transparent.", True)])

# ------------------------------------------------------------------ 4
STAGES["TempleCourt"] = dict(
    title="Temple Courtyard", inspired="the breakable, many-level stages of Dead or Alive",
    idea="A snowy stone courtyard before a mountain temple. The wooden gate at the right end breaks and the loser falls down a terrace into a frozen garden.",
    arena=dict(left=-7, right=7, half=4.5, fence="wood_gate", second=(16, 6, 1.8)), light="Clear Day", background=(0.62, 0.70, 0.82), fog=((0.72, 0.78, 0.87), 30, 140), points=[], particles="snow",
    floor="court_stone", second_floor="snow_garden", sky="mountain_sky",
    people=[person("monk", 1.7, "Elderly temple monk with shaved head in a simple dark gray and brown robe that ends above the ankles.", "slow breathing idle or a bow", [(-4.6, 5.2, 0, 25)])],
    assets=[
        asset("temple_hall", (13.0, 5.0, 8.5), 15000, "East Asian mountain temple hall, seen from the front: wide sweeping tiled roof with snow on it, dark red wooden columns, closed lattice doors, raised stone base with five steps, bronze ornaments.",
              [("b", 0, .4, 0, 13, 4.2, .9, "#8f8f94"), ("b", 0, .8, .9, 10, 3, 3, "#7b2a24"), ("b", 0, .4, 3.9, 13, 5, .5, "#39424f"), ("b", 0, .6, 4.4, 9.6, 3.6, 1.4, "#e8eef6"), ("b", 0, .7, 5.8, 6, 2, 1.2, "#39424f"), ("b", 0, -2.1, 0, 3, 1, .45, "#a3a3a8")] + [("c", x, -1, .9, .2, 3, "#9b3a2f") for x in (-4.6, -2.3, 2.3, 4.6)],
              [(0, 8.6, 0, 0, 1)]),
        asset("court_wall", (4.0, 0.7, 2.6), 2500, "Straight section of a temple wall: white plaster on a grey stone base, small grey tiled roof with snow along the top, both ends cut flat so copies join.",
              [("b", 0, 0, 0, 4, .6, .7, "#8a8b90"), ("b", 0, 0, .7, 4, .45, 1.4, "#ece7dc"), ("b", 0, 0, 2.1, 4, .7, .25, "#3d4651"), ("b", 0, 0, 2.35, 4, .6, .15, "#f3f7fb")],
              row((-6, -2, 2, 6), -5.1, 180) + [(-7.9, y, 0, 90, 1) for y in (-3.2, .8, 4.8)]),
        asset("wood_gate", (8.8, 0.8, 3.4), 6000, "Wide closed wooden temple gate barrier: thick dark red planks with iron bands and bronze studs between three heavy posts, small snowy tiled roof on top.",
              [("b", 0, 0, 0, 8.4, .25, 2.7, "#7c2d25")] + [("b", x, 0, 0, .4, .5, 3, "#54201b") for x in (-4.2, 0, 4.2)] + [("b", 0, 0, 3, 8.8, .8, .3, "#3d4651"), ("b", 0, -.15, 1.2, 8.4, .05, .15, "#c39a4a")], [(7.45, 0, 0, 90, 1)]),
        asset("lion_statue", (1.2, 1.6, 2.3), 6000, "Guardian lion statue of grey stone, sitting proudly on a square carved pedestal, curly mane, open mouth, a little snow on head and back.",
              [("b", 0, 0, 0, 1.2, 1.5, .8, "#85878c"), ("b", 0, .1, .8, .8, 1.1, .9, "#a5a7ac"), ("s", 0, -.3, 1.9, .42, "#b1b3b8")], [(-3.2, 5.2, 0, 0, 1), (3.2, 5.2, 0, 0, 1)]),
        asset("stone_lantern", (0.9, 0.9, 2.1), 2500, "Traditional stone garden lantern with a wide curved cap covered by snow, warm light glowing inside the small openings.",
              [("c", 0, 0, 0, .4, .3, "#8c8d92"), ("c", 0, 0, .3, .16, .9, "#97999e"), ("b", 0, 0, 1.2, .5, .5, .4, "#ffcf7a"), ("c", 0, 0, 1.6, .5, .4, "#eef3f8", .1)], [(-6, 4.9, 0, 0, 1), (6, 4.9, 0, 0, 1), (-5.8, -5.0, 0, 0, 1), (9.4, 6.9, -1.8, 0, 1), (9.4, -6.9, -1.8, 0, 1)], .6),
        asset("incense_burner", (1.4, 1.4, 1.7), 4000, "Large round bronze temple incense burner on three legs with two handles and a small roof, green patina, dragon ornaments.",
              [("c", 0, 0, .4, .5, .7, "#6b7a5a", .65), ("c", 0, 0, 1.2, .6, .4, "#55634a", .15), ("c", 0, 0, 0, .3, .4, "#4b573f")], [(0, 5.3, 0, 0, 1)]),
        asset("bell_tower", (4.0, 4.0, 5.6), 9000, "Open wooden bell pavilion on a square stone base, four thick posts, curved snowy tiled roof, one big green bronze bell hanging in the middle.",
              [("b", 0, 0, 0, 4, 4, .7, "#8a8b90"), ("c", 0, 0, 1.5, .7, 1.6, "#5a6e58", .5), ("b", 0, 0, 3.7, 4, 4, .4, "#39424f"), ("b", 0, 0, 4.1, 2.8, 2.8, .9, "#eaf0f7")] + [("c", x, y, .7, .15, 3, "#7b2a24") for x in (-1.5, 1.5) for y in (-1.5, 1.5)], [(-11, 7.6, 0, 0, 1)]),
        asset("snow_pine", (3.6, 3.6, 6.5), 4000, "Old mountain pine tree with a bent trunk and layered cloud-shaped branches carrying thick snow, foliage modeled as solid volumes, flat root base.",
              [("c", 0, 0, 0, .22, 4, "#4b382e", .15), ("c", 0, 0, 2.4, 1.7, 1, "#33503f", .8), ("c", .2, 0, 3.8, 1.3, .9, "#dfe9f0", .5), ("c", 0, 0, 5, .8, 1.2, "#3c5c48", .1)],
              [(-11.5, -2, 0, 0, 1.1), (-10, -8, 0, 90, 1), (-3, -9, 0, 40, 1.2), (4.5, -8.5, 0, 10, 1), (11, 9, -1.8, 0, 1), (16, 9.0, -1.8, 70, 1.2), (19, 3, -1.8, 20, 1), (19, -4, -1.8, 200, 1.2), (14, -8.6, -1.8, 100, 1), (8.6, 10.5, 0, 60, 1.1)]),
        asset("terrace_wall", (4.2, 0.6, 1.8), 1500, "Straight section of a rough stone retaining wall, big fitted grey blocks, snow on the top edge, icicles, both ends cut flat so copies join.",
              [("b", 0, 0, 0, 4.2, .5, 1.7, "#77797f"), ("b", 0, 0, 1.7, 4.2, .6, .1, "#f0f5fa")], [(7.8, y, -1.85, 90, 1) for y in (-6.3, -2.1, 2.1, 6.3)]),
        asset("peak", (60, 40, 38), 5000, "Steep snowy mountain peak with sharp ridges, blue shadows and dark rock faces, wide base, flat bottom.",
              [("c", 0, 0, 0, 28, 36, "#aebdd2", 1), ("c", 16, 4, 0, 18, 22, "#93a5c0", 1)], [(-40, 100, -12, 0, 1), (45, 115, -12, 60, 1.2), (115, 20, -12, 120, 1), (-110, -10, -12, 200, 1.1), (10, -115, -12, 10, 1.2)])],
    images=[image("court_stone", (2048, 2048), "Old square grey courtyard flagstones, 1 meter wide each, light frost and snow in the joints, cleared by many steps." + FLOOR),
            image("snow_garden", (2048, 2048), "Fresh snow over raked gravel and frozen moss with a few red maple leaves." + FLOOR),
            image("mountain_sky", (4096, 2048), "Cold clear winter morning sky with thin high clouds, far snowy mountain chain above a sea of fog." + SKY)])

# ------------------------------------------------------------------ 5
STAGES["SchoolRoof"] = dict(
    title="School Rooftop at Dusk", inspired="the schools of Rival Schools and Project Justice; home stage for Zaki and Powered Akira",
    idea="The flat roof of a high school after class, long light and a city turning on its windows. The wire fence at the right end breaks; the lower roof of the gym lies behind it.",
    arena=dict(left=-7.5, right=7.5, half=4.6, fence="fence", second=(16, 5.6, 3.0)), ring_out=True,          # 3 m: from 2.5 m on the fighters don't jump after a fallen opponent
    light="Sunset", background=(0.45, 0.26, 0.34), fog=((0.60, 0.36, 0.38), 40, 170),
    points=[((-6.5, 3.9, 2.7), (2.4, 1.8, 1.0), 6), ((11.8, 5.6, 1.5), (2.2, 1.6, .9), 7)], particles=None, floor="roof_concrete", second_floor="gym_roof", sky="dusk_sky", around="fence",
    people=[person("student_a", 1.78, "Batsu Ichimonji from Project Justice, made from the disc with pj_spectator.py.", "wipes his nose, then pumps his fist", [(-1.0, 5.4, 0, 10)]),
            person("student_b", 1.64, "Hinata Wakaba from Project Justice, made from the disc with pj_spectator.py.", "cheers with small jumps", [(1.1, 5.3, 0, -10)])],
    assets=[
        asset("stair_house", (4.2, 3.2, 3.2), 5000, "Small rooftop stairwell building of a Japanese high school: off-white concrete, one grey steel door with a wire glass window, wall lamp, flat roof with a low edge, water stains.",
              [("b", 0, 0, 0, 4.2, 3.2, 3, "#cfc4b8"), ("b", 0, 0, 3, 4.4, 3.4, .2, "#a89c92"), ("b", -.8, -1.62, 0, 1, .06, 2.1, "#6f7780"), ("b", .2, -1.65, 2.1, .3, .15, .2, "#ffe3a8")], [(-4.8, 6.6, 0, 0, 1)]),
        asset("water_tank", (2.8, 2.8, 4.6), 5000, "Rooftop water tank: round pale green steel tank with a cone lid on a solid steel frame with ladder, rust streaks at the seams.",
              [("c", 0, 0, 1.6, 1.3, 2.4, "#9db8a5"), ("c", 0, 0, 4, 1.35, .5, "#86a08e", .2)] + [("b", x, y, 0, .18, .18, 1.6, "#5c646b") for x in (-.9, .9) for y in (-.9, .9)], [(.6, 7.2, 0, 0, 1)]),
        asset("ac_units", (3.2, 1.2, 1.5), 3000, "Row of three grey rooftop air conditioning units on a concrete base, round fan grilles modeled as solid discs, thick insulated pipes.",
              [("b", x, 0, .15, .95, .9, 1.3, "#b9bcc0") for x in (-1.05, 0, 1.05)] + [("b", 0, 0, 0, 3.2, 1.2, .15, "#8d8a88")] + [("b", x, -.47, .5, .6, .03, .6, "#4d5257") for x in (-1.05, 0, 1.05)], [(4.8, 6, 0, 0, 1), (-6, -6.2, 0, 180, 1), (13, 6.9, -2.2, 0, 1)]),
        asset("bench", (1.8, 0.6, 0.8), 1200, "Simple school bench with a faded blue plastic seat and back on a steel frame.",
              [("b", 0, 0, .4, 1.8, .45, .06, "#4b78b0"), ("b", 0, .25, .45, 1.8, .05, .35, "#4b78b0"), ("b", -.7, 0, 0, .06, .4, .4, "#666b70"), ("b", .7, 0, 0, .06, .4, .4, "#666b70")], [(-1.6, 5.5, 0, 0, 1), (2.9, 5.4, 0, 0, 1), (1, -5.6, 0, 180, 1)]),
        asset("planter", (1.8, 0.7, 1.0), 1800, "Long concrete planter box with low round green bushes and a few yellow flowers, leaves modeled as solid volumes.",
              [("b", 0, 0, 0, 1.8, .7, .45, "#a39a90"), ("s", -.5, 0, .6, .33, "#4d7a4a"), ("s", .1, 0, .65, .36, "#58874f"), ("s", .6, 0, .58, .3, "#4d7a4a")], [(6.9, 5.5, 0, 0, 1), (4, -5.7, 0, 180, 1), (-2.6, -5.7, 0, 180, 1)]),
        asset("speaker_pole", (0.8, 0.8, 4.2), 1800, "Steel pole with four grey horn loudspeakers pointing in different directions, bolted base plate.",
              [("c", 0, 0, 0, .07, 4, "#7f858b"), ("b", 0, 0, 3.5, .8, .3, .35, "#c5c8cb"), ("b", 0, 0, 3.05, .3, .8, .35, "#c5c8cb")], [(7.1, 5.6, 0, 0, 1), (-7.2, -5.7, 0, 0, 1)]),
        asset("clock_tower", (4.0, 4.0, 9.0), 6000, "School clock tower top, square off-white concrete tower with one large round clock without numbers on each side, small flat roof with a flag pole.",
              [("b", 0, 0, 0, 3.6, 3.6, 8, "#d8cdbf"), ("b", 0, 0, 8, 4, 4, .3, "#9c8f86"), ("b", 0, -1.83, 5.6, 1.7, .06, 1.7, "#fff3cf"), ("b", 0, 1.83, 5.6, 1.7, .06, 1.7, "#fff3cf")], [(-14, 9, -2.2, 20, 1)], .4),
        asset("school_wing", (22, 7, 9), 6000, "Three-storey wing of a Japanese high school seen from the front, long rows of windows, some lit warm, off-white concrete, flat roof with a low edge, one entrance.",
              [("b", 0, 0, 0, 22, 7, 9, "#c9bdb0")] + [("b", x * 2.0, -3.53, z, 1.4, .06, 1.3, "#ffd98a" if (x + int(z)) % 3 == 0 else "#54657c") for x in range(-5, 6) for z in (1.2, 4.0, 6.8)], [(4, 34, -11, 0, 1), (-32, 6, -11, 90, 1), (2, -36, -11, 180, 1)], .4),
        asset("city_block", (16, 12, 24), 5000, "Group of four plain modern city apartment and office towers of different heights standing close together, many small windows, some lit warm yellow, flat bottom.",
              [("b", -4.5, 0, 0, 6, 9, 17, "#5d5468"), ("b", 2, 1, 0, 6, 9, 24, "#524a5f"), ("b", 6.4, -2, 0, 3.6, 7, 12, "#6b5f70")] + [("b", x, -4.6, z, .7, .06, .7, "#ffcf80") for x in (-6.2, -4.4, -2.9) for z in (4, 7, 11, 14)],
              [(-45, 80, -18, 0, 1), (-18, 95, -18, 15, 1.3), (14, 85, -18, 0, 1), (44, 95, -18, -10, 1.4), (75, 60, -18, 60, 1.1), (88, 15, -18, 90, 1.3), (85, -30, -18, 110, 1), (55, -75, -18, 150, 1.3), (15, -90, -18, 180, 1.1), (-25, -85, -18, 190, 1.4), (-70, -55, -18, 230, 1.1), (-88, 0, -18, 270, 1.3), (-78, 45, -18, 300, 1)], .5)],
    images=[image("roof_concrete", (2048, 2048), "Light grey waterproof concrete roof floor with expansion joints every 2 meters, faint stains, thin faded green court line." + FLOOR),
            image("gym_roof", (2048, 2048), "Green painted sheet metal roof with straight seams, slightly dusty." + FLOOR),
            image("dusk_sky", (4096, 2048), "Dusk sky after sunset, orange to purple with pink clouds, first stars, distant hazy Japanese city skyline with lit windows." + SKY),
            image("fence", (1024, 1024), "Chain-link fence with a metal frame, seen exactly from the front, everything between the wires fully transparent, seamless from left to right.", True)])
