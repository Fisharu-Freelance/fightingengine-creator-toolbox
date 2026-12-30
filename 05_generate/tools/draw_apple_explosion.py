"""Draw an original, transparent sprite sheet for Donald's apple explosion."""

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw


FRAME_SIZE = 96
FRAME_COUNT = 8


def burst_points(cx, cy, radius, phase):
    points = []
    for index in range(32):
        angle = 2 * math.pi * index / 32 - math.pi / 2
        spike = 1.0 if index % 2 == 0 else 0.68
        wobble = 0.92 + 0.08 * math.sin(index * 2.37 + phase)
        distance = radius * spike * wobble
        points.append((cx + math.cos(angle) * distance,
                       cy + math.sin(angle) * distance))
    return points


def draw_frame(frame_index):
    image = Image.new("RGBA", (FRAME_SIZE, FRAME_SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    progress = (frame_index + 1) / FRAME_COUNT
    radius = 12 + 33 * math.sin(math.pi * progress) ** 0.72
    cx = cy = FRAME_SIZE / 2
    phase = frame_index * 0.61

    # A dark-red rim, orange flame, and bright yellow core keep the burst legible.
    draw.polygon(burst_points(cx, cy, radius + 4, phase), fill=(168, 38, 20, 245))
    draw.polygon(burst_points(cx, cy, radius, phase + 0.12), fill=(255, 105, 24, 250))
    inner_radius = radius * (0.53 if frame_index < 5 else 0.4)
    draw.polygon(burst_points(cx, cy, inner_radius, phase + 0.3), fill=(255, 221, 72, 255))
    core = max(3, int(inner_radius * 0.36))
    draw.ellipse((cx - core, cy - core, cx + core, cy + core),
                 fill=(255, 255, 204, 255))

    # Small ember flecks move outward as the burst expands and fade at the end.
    ember_alpha = max(0, int(255 * (1 - max(0, progress - 0.55) / 0.45)))
    for index in range(6):
        angle = phase + index * math.tau / 6
        distance = radius * (0.72 + 0.12 * (index % 3))
        x = cx + math.cos(angle) * distance
        y = cy + math.sin(angle) * distance
        size = 2 + index % 2
        draw.ellipse((x - size, y - size, x + size, y + size),
                     fill=(255, 190, 48, ember_alpha))
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="path for the horizontal PNG sprite sheet")
    args = parser.parse_args()

    sheet = Image.new("RGBA", (FRAME_SIZE * FRAME_COUNT, FRAME_SIZE), (0, 0, 0, 0))
    for frame_index in range(FRAME_COUNT):
        sheet.paste(draw_frame(frame_index), (frame_index * FRAME_SIZE, 0))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    print(f"Wrote {FRAME_COUNT} transparent frames ({sheet.width}x{sheet.height}) to {args.output}")


if __name__ == "__main__":
    main()
