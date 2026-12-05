"""Compare the production GPU frame upload with tex3ds's RGBA8 output."""
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from PIL import Image
from build_assets import ROOT

HARNESS = r'''
#include "ui_texture.h"
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    if (argc != 4) return 1;
    Animation a = {0};
    if (!animationLoad(&a, argv[1])) return 1;
    a.frame = strtoul(argv[2], NULL, 10);
    uint8_t data[UI_TEXTURE_SIZE * UI_TEXTURE_SIZE * 4];
    if (!uiTexturePack(data, &a)) { animationFree(&a); return 2; }
    FILE *f = fopen(argv[3], "wb");
    if (!f) { animationFree(&a); return 1; }
    int ok = fwrite(data, 1, sizeof(data), f) == sizeof(data);
    ok = fclose(f) == 0 && ok;
    animationFree(&a);
    return ok ? 0 : 1;
}
'''


def main():
    checked = []
    with tempfile.TemporaryDirectory(prefix="pet3ds-ui-texture-") as directory:
        temp = Path(directory)
        source = temp / 'check.c'
        source.write_text(HARNESS)
        binary = temp / 'check'
        subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=address,undefined', '-I', str(ROOT / 'include'),
                        str(source), str(ROOT / 'source/ui_texture.c'),
                        str(ROOT / 'source/pets.c'), str(ROOT / 'source/behavior.c'), str(ROOT / 'source/storage.c'),
                        '-o', str(binary)], check=True)
        for name in ['cat_black_idle', 'cat_black_wallclimb', 'dog_brown_walk', 'crab_red_idle']:
            animation = ROOT / 'romfs/pets' / (name + '.p3a')
            data = animation.read_bytes()
            width, height, count = struct.unpack_from('<3H', data, 6)
            for frame in [0, count - 1]:
                start = 12 + count * 2 + frame * width * height * 4
                image = Image.new('RGBA', (64, 64))
                image.paste(Image.frombytes('RGBA', (width, height),
                                           data[start:start + width * height * 4]), (0, 0))
                png, reference, actual = temp / 'source.png', temp / 'reference.bin', temp / 'actual.bin'
                image.save(png)
                subprocess.run(['/opt/devkitpro/tools/bin/tex3ds', '-r', '-z', 'none', '-f', 'rgba8',
                                '-o', str(reference), str(png)], check=True)
                subprocess.run([str(binary), str(animation), str(frame), str(actual)], check=True)
                encoded = reference.read_bytes()
                assert encoded[:4] == bytes.fromhex('00004000')
                assert actual.read_bytes() == encoded[4:], (name, frame)
                checked.append({'animation': name, 'frame': frame})
            invalid = subprocess.run([str(binary), str(animation), str(count), str(temp / 'invalid.bin')])
            assert invalid.returncode == 2
    report = {'status': 'passed', 'checks': ['exact tex3ds RGBA8 match', 'rectangular frames',
              'transparent padding', 'first and last animation frames', 'out-of-range frame rejected'],
              'frames': checked}
    output = ROOT / 'build/ui-preview/texture-report.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print('Production preview textures match tex3ds byte-for-byte; frame validation passed')


if __name__ == '__main__':
    main()
