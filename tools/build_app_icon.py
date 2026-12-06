"""Draw the shared CIA/3DSX fox icon on a native pixel grid."""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def main():
    image = Image.new("RGBA", (24, 24), (20, 51, 58, 255))
    sky = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(sky)
    for y in range(24):
        ratio = y / 23
        color = tuple(round(a + (b - a) * ratio) for a, b in zip((233, 252, 237), (161, 220, 202)))
        draw.line((0, y, 23, y), fill=color + (255,))
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).rounded_rectangle((1, 1, 22, 22), radius=3, fill=255)
    image.paste(sky, (0, 0), mask)
    draw = ImageDraw.Draw(image)
    draw.line((4, 1, 19, 1), fill=(248, 255, 243))
    draw.ellipse((18, 3, 21, 6), fill=(250, 216, 158))
    draw.polygon([(1, 18), (5, 16), (9, 17), (13, 16), (19, 18), (22, 17),
                  (22, 22), (1, 22)], fill=(87, 165, 143))
    draw.line((3, 21, 20, 21), fill=(178, 231, 170))

    ink, orange, shadow = (48, 51, 46), (239, 133, 48), (177, 87, 35)
    cream, light = (255, 237, 209), (255, 187, 109)
    draw.rectangle((7, 17, 17, 20), fill=shadow)
    draw.rectangle((10, 18, 14, 20), fill=cream)
    draw.polygon([(4, 10), (5, 8), (5, 5), (7, 5), (10, 8), (14, 8), (17, 5),
                  (19, 5), (19, 8), (20, 10), (20, 14), (18, 17), (15, 19),
                  (9, 19), (6, 17), (4, 14)], fill=ink)
    draw.polygon([(5, 10), (6, 8), (6, 6), (9, 9), (15, 9), (18, 6), (18, 8),
                  (19, 10), (19, 14), (17, 16), (14, 18), (10, 18), (7, 16),
                  (5, 14)], fill=orange)
    draw.rectangle((6, 7, 7, 8), fill=shadow)
    draw.rectangle((17, 7, 18, 8), fill=shadow)
    draw.rectangle((9, 9, 15, 10), fill=light)
    draw.polygon([(5, 13), (7, 14), (9, 15), (11, 15), (12, 14), (13, 15),
                  (15, 15), (17, 14), (19, 13), (18, 16), (14, 18),
                  (10, 18), (6, 16)], fill=cream)
    for x in (8, 15):
        draw.rectangle((x, 12, x + 1, 13), fill=ink)
        draw.point((x, 12), fill=(255, 255, 241))
    draw.rectangle((11, 15, 13, 15), fill=ink)
    draw.point((12, 16), fill=ink)
    draw.rectangle((3, 19, 4, 20), fill=(173, 226, 157))
    draw.rectangle((20, 19, 21, 20), fill=(173, 226, 157))

    icon = image.resize((48, 48), Image.Resampling.NEAREST)
    icon.save(ROOT / "icon.png")
    icon.resize((480, 480), Image.Resampling.NEAREST).save(ROOT / "build/app-icon-preview.png")
    print("Shared CIA/3DSX icon:", ROOT / "icon.png")
    print("Enlarged preview:", ROOT / "build/app-icon-preview.png")


if __name__ == "__main__":
    main()
