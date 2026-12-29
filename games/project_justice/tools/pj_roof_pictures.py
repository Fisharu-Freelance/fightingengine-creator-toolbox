"""The four pictures of our SchoolRoof stage, put together from the game's own stage textures (pj_stage.py first).

    python pj_roof_pictures.py 01_extract/raw/project_justice/stages 07_test/stages/assets/SchoolRoof
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw


def main(src, out):
    def pic(stage, n):
        return Image.open(os.path.join(src, "stage_%d" % stage, "%02d.png" % n)).convert("RGBA")
    os.makedirs(out, exist_ok=True)
    grow = Image.BICUBIC
    # floor: concrete slabs of the schoolyard's roof edge, 2 m each, one worn court line
    slab = pic(13, 46).convert("RGB").crop((4, 1, 63, 60)).resize((1024, 1024), grow)
    floor = Image.new("RGB", (2048, 2048))
    for k in range(4):
        floor.paste(slab.transpose(Image.FLIP_LEFT_RIGHT) if k in (1, 2) else slab, (k % 2 * 1024, k // 2 * 1024))
    f = np.asarray(floor, float)
    f = (f - f.mean((0, 1))) * .8 + [158, 154, 148]
    rnd = np.random.default_rng(3)
    stain = np.asarray(Image.fromarray(np.tile(rnd.integers(0, 255, (8, 8), np.uint8), (3, 3))).resize((6144, 6144), grow).crop((2048, 2048, 4096, 4096)), float)
    f += (stain[..., None] - 128) * .08
    for a in (0, 1024):                                          # joints
        f[a:a + 14] *= .62
        f[:, a:a + 14] *= .62
    worn = np.asarray(Image.fromarray(np.tile(rnd.integers(60, 255, (64, 4), np.uint8), (1, 1))).resize((44, 2048)), float)[..., None] / 255 * .45
    f[:, 1500:1544] = f[:, 1500:1544] * (1 - worn) + np.array([70, 128, 96]) * worn
    Image.fromarray(f.clip(0, 255).astype(np.uint8)).save(os.path.join(out, "roof_concrete.png"))
    # gym roof: green paint times the ribs of a corrugated wall
    paint = np.asarray(pic(18, 2).convert("RGB"), float)
    paint = np.asarray(Image.fromarray(np.vstack([np.hstack([paint, paint[:, ::-1]])] * 1 + [np.hstack([paint, paint[:, ::-1]])[::-1]]).astype(np.uint8)).resize((2048, 2048), grow), float)
    rib = np.asarray(pic(12, 19).convert("L"), float)[10:60].mean(0)[:32]
    rib = np.interp(np.linspace(0, 64, 1024, endpoint=False), np.arange(65), np.r_[rib, rib[::-1], rib[0]])
    rib = np.tile(rib / rib.mean(), 2)
    g = paint * (.55 + .45 * rib[None, :, None])
    for a in range(0, 2048, 256):                                # standing seams every half metre
        g[:, a:a + 10] *= .6
        g[:, a + 10:a + 18] *= 1.25
    Image.fromarray(g.clip(0, 255).astype(np.uint8)).save(os.path.join(out, "gym_roof.png"))
    # sky: colours by height, clouds of the garden at sunset, skyline of the night railway
    H, W, horizon = 2048, 4096, 1536
    at = np.array([0, 500, 950, 1300, 1536, 2047])
    rgb = np.array([[38, 26, 78], [92, 48, 122], [186, 82, 116], [250, 138, 84], [255, 190, 110], [66, 40, 74]], float)
    sky = np.stack([np.interp(np.arange(H), at, rgb[:, c]) for c in range(3)], 1)[:, None].repeat(W, 1)
    cloud = np.asarray(pic(15, 20).convert("RGB").transpose(Image.FLIP_TOP_BOTTOM).resize((1024, 900), grow), float)
    cloud = np.hstack([cloud, cloud[:, ::-1]] * 2)
    detail = cloud - cloud.mean(1, keepdims=True)
    fade = np.sin(np.linspace(0, np.pi, 900))[:, None, None]
    sky[600:1500] += detail * fade * 2.2
    img = Image.fromarray(sky.clip(0, 255).astype(np.uint8))
    town = pic(14, 12).transpose(Image.FLIP_TOP_BOTTOM)
    full = np.asarray(town)[..., 3] > 127
    rows = full.mean(1) > .02
    edge = [k for k in range(257) if (k < 256 and rows[k]) != (k > 0 and rows[k - 1])]
    strips = [town.crop((0, a, 256, b)) for a, b in zip(edge[::2], edge[1::2]) if b - a > 8]
    strips = [s for s in strips if (np.asarray(s)[-3:, :, 3] > 127).mean() > .5]
    d = ImageDraw.Draw(img)
    d.rectangle([0, horizon - 6, W, H], fill=(34, 24, 50))
    for layer, (size, haze) in enumerate(((3, .55), (5, .15))):
        x, k = -layer * 300, layer
        while x < W:
            s = strips[k % len(strips)].resize((256 * size, strips[k % len(strips)].height * size), Image.NEAREST)
            a = np.asarray(s, float).copy()
            a[..., :3] = a[..., :3] * (1 - haze) + np.array([150, 80, 110]) * haze + np.array([14, 8, 24]) * (1 - haze)
            s = Image.fromarray(a.clip(0, 255).astype(np.uint8))
            for shift in (0, W, -W):                             # left and right edge meet
                img.paste(s, (x + shift, horizon - s.height + 4), s.split()[3].point(lambda v: 255 * (v > 127)))
            x, k = x + s.width, k + 1
            if x + 256 * size > W and x < W:
                x = W if layer == 0 else x
    img.save(os.path.join(out, "dusk_sky.png"))
    # fence: the stadium's wire mesh, made brighter, in a steel frame
    mesh = np.asarray(pic(18, 0))
    a = Image.fromarray(np.tile((mesh[..., 3] > 60).astype(np.uint8) * 255, (2, 2))).resize((1024, 1024), Image.BICUBIC)
    a = np.asarray(a) > 110
    o = np.zeros((1024, 1024, 4), np.uint8)
    o[a] = (150, 156, 160, 255)
    shade = lambda n: (150 + 70 * np.sin(np.linspace(0, np.pi, n)))
    for y in (0, 984):
        o[y:y + 40] = np.dstack([np.repeat(shade(40)[:, None], 1024, 1)] * 3 + [np.full((40, 1024), 255)])
    for x, n in ((0, 20), (1004, 20)):                           # half a post on each side: together one where two pieces meet
        half = shade(40)[20:] if x == 0 else shade(40)[:20]
        o[:, x:x + n] = np.dstack([np.repeat(half[None], 1024, 0)] * 3 + [np.full((1024, n), 255)])
    Image.fromarray(o).save(os.path.join(out, "fence.png"))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
