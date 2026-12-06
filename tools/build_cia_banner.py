"""Compose the HOME banner from Pet3DS's original catalogue sprites."""

import json
from pathlib import Path
import struct

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SIZE = (256, 128)
GLYPHS = {
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01111"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
}


def pet_sprite(species, color):
    variants = json.loads((ROOT / "assets/catalogue.json").read_text())["variants"]
    variant = next(v for v in variants if v["type"] == species and v["color"] == color)
    action = next(a for a in variant["animations"] if a["name"] == "idle")
    data = (ROOT / "romfs/pets" / action["file"]).read_bytes()
    assert data[:4] == b"P3DP"
    _, width, height, frames = struct.unpack_from("<4H", data, 4)
    start = 12 + frames * 2
    image = Image.frombytes("RGBA", (width, height), data[start:start + width * height * 4])
    image = image.crop(image.getbbox())
    return image.resize((image.width * 2, image.height * 2), Image.Resampling.NEAREST)


def cloud(draw, x, y, width):
    shape = [(x, y + 6), (x + 6, y + 6), (x + 6, y + 2), (x + 14, y + 2),
             (x + 14, y), (x + 24, y), (x + 24, y + 4), (x + width - 4, y + 4),
             (x + width - 4, y + 8), (x + width, y + 8), (x + width, y + 12), (x, y + 12)]
    draw.polygon([(a, b + 2) for a, b in shape], fill=(176, 223, 210))
    draw.polygon(shape, fill=(246, 255, 247))


def pixel_title(draw, text, y):
    scale = 4
    width = (len(text) * 6 - 1) * scale
    left = (SIZE[0] - width) // 2
    for offset, color in (((0, 2), (247, 255, 240)), ((0, 0), (25, 78, 78))):
        for index, char in enumerate(text):
            for row, bits in enumerate(GLYPHS[char]):
                for column, bit in enumerate(bits):
                    if bit == "1":
                        x = left + (index * 6 + column) * scale + offset[0]
                        top = y + row * scale + offset[1]
                        draw.rectangle((x, top, x + scale - 1, top + scale - 1), fill=color)


def main():
    image = Image.new("RGBA", SIZE, (20, 51, 58, 255))
    sky = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(sky)
    for y in range(SIZE[1]):
        ratio = y / (SIZE[1] - 1)
        color = tuple(round(a + (b - a) * ratio) for a, b in zip((233, 252, 237), (161, 220, 202)))
        draw.line((0, y, 255, y), fill=color + (255,))
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).rounded_rectangle((4, 4, 251, 123), radius=12, fill=255)
    image.paste(sky, (0, 0), mask)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 4, 251, 123), radius=12, outline=(94, 165, 149), width=1)
    draw.line((18, 5, 237, 5), fill=(248, 255, 243))

    # Small, restrained details frame the title without competing with it.
    draw.ellipse((215, 12, 239, 36), fill=(250, 216, 158))
    draw.ellipse((220, 17, 234, 31), fill=(255, 233, 179))
    cloud(draw, 10, 25, 35)
    cloud(draw, 216, 49, 28)
    draw.polygon([(5, 91), (23, 87), (43, 79), (62, 79), (82, 88), (100, 93),
                  (124, 83), (150, 80), (170, 83), (192, 94), (220, 89), (250, 88),
                  (250, 121), (5, 121)], fill=(132, 198, 176))
    draw.polygon([(5, 103), (28, 98), (48, 97), (70, 105), (96, 104), (117, 98),
                  (142, 95), (168, 99), (194, 104), (220, 101), (250, 102),
                  (250, 121), (5, 121)], fill=(87, 165, 143))

    pixel_title(draw, "Pet3DS", 16)
    subtitle = "HOME MENU PETS"
    font = ImageFont.load_default(size=10)
    bounds = draw.textbbox((0, 0), subtitle, font=font)
    draw.text(((256 - bounds[2]) // 2, 51), subtitle, font=font, fill=(56, 113, 104))

    draw.rectangle((5, 111, 250, 117), fill=(65, 144, 119))
    draw.line((7, 111, 248, 111), fill=(178, 231, 170), width=2)
    draw.line((12, 118, 243, 118), fill=(38, 111, 100), width=3)

    for species, color, center, baseline in (("cat", "gray_white", 49, 111),
                                             ("fox", "red", 128, 111),
                                             ("dog", "brown", 205, 111)):
        pet = pet_sprite(species, color)
        draw.ellipse((center - pet.width // 2 + 3, baseline - 3, center + pet.width // 2 - 3, baseline + 2),
                     fill=(40, 114, 100))
        image.alpha_composite(pet, (center - pet.width // 2, baseline - pet.height))

    # Edge plants and flower accents are aligned to the same native pixel grid.
    for x in (14, 237):
        draw.line((x, 110, x, 102), fill=(38, 114, 100), width=2)
        draw.rectangle((x - 4, 102, x - 1, 105), fill=(173, 226, 157))
        draw.rectangle((x + 2, 105, x + 5, 108), fill=(173, 226, 157))
    for x, y in ((24, 116), (226, 116)):
        draw.rectangle((x - 2, y, x + 2, y), fill=(255, 231, 211))
        draw.rectangle((x, y - 2, x, y + 2), fill=(255, 231, 211))
        draw.point((x, y), fill=(239, 161, 122))

    output = ROOT / "assets/cia/banner.png"
    image.save(output)
    preview = ROOT / "build/cia-banner-preview.png"
    image.resize((1024, 512), Image.Resampling.NEAREST).save(preview)
    print("HOME banner:", output)
    print("Enlarged preview:", preview)


if __name__ == "__main__":
    main()
