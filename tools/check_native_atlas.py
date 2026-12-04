"""Verify compact atlas references against every original RGBA frame and duration."""
import json
import struct

from build_assets import ROOT, ACTIONS
from build_home_support import Profile


def unpack_texture(path):
    packed = path.read_bytes()
    assert packed[:4] == b'P3TX'
    size = struct.unpack_from('<I', packed, 4)[0]
    output = bytearray()
    position = 8
    while position < len(packed):
        packet = struct.unpack_from('<I', packed, position)[0]
        position += 4
        count = packet & 0x7fffffff
        assert count
        if packet & 0x80000000:
            output.extend(bytes(count))
        else:
            output.extend(packed[position:position + count])
            position += count
    assert len(output) == size
    return output


def main():
    variants = json.loads((ROOT / 'assets/catalogue.json').read_text())['variants']
    checked_frames = 0
    rows = []
    for variant in variants:
        name = variant['type'] + '_' + variant['color']
        packed = (ROOT / 'romfs/native' / (name + '.p3p')).read_bytes()
        assert packed[:8] == struct.pack('<4sI', b'P3NP', 3)
        profile = Profile.from_buffer_copy(packed[8:240])
        frames = struct.unpack_from('<192H', packed, 240)
        atlas = unpack_texture(ROOT / 'romfs/native' / (name + '.p3t'))
        width, height = struct.unpack_from('<HH', atlas, len(atlas) - 12)
        assert atlas[-8] == 7 and len(atlas) == width * height * 2 + 40
        tiles = []
        for cell in range(profile.atlasFrameCount):
            column = cell & ((1 << profile.columnShift) - 1)
            row = cell >> profile.columnShift
            tile = []
            for y in range(profile.height):
                for x in range(profile.width):
                    tx, ty = column * profile.cellWidth + x, height - 1 - (row * profile.cellHeight + y)
                    morton = sum(((tx >> bit) & 1) << (2 * bit) | ((ty >> bit) & 1) << (2 * bit + 1) for bit in range(3))
                    offset = ((ty // 8 * (width // 8) + tx // 8) * 64 + morton) * 2
                    tile.append(struct.unpack_from('<H', atlas, offset)[0])
            tiles.append(tile)
        unique = set()
        for animation in variant['animations']:
            action = ACTIONS.index(animation['name'])
            assert profile.frames[action] == animation['frames']
            data = (ROOT / 'romfs/pets' / animation['file']).read_bytes()
            stride = profile.width * profile.height * 4
            start = 12 + animation['frames'] * 2
            for frame in range(animation['frames']):
                reference = data[start + frame * stride:start + (frame + 1) * stride]
                unique.add(reference)
                entry = frames[profile.first[action] + frame]
                cell, milliseconds = entry >> 8, (entry & 255) * 10
                assert milliseconds == animation['duration_ms'][frame], (name, action, frame)
                assert cell < profile.atlasFrameCount
                expected = [((r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | 1) if a else 0
                            for r, g, b, a in zip(reference[::4], reference[1::4], reference[2::4], reference[3::4])]
                assert tiles[cell] == expected, (name, animation['name'], frame, cell)
                checked_frames += 1
        assert profile.atlasFrameCount == len(unique)
        rows.append({'variant': name, 'logical_frames': profile.frameCount,
                     'atlas_frames': profile.atlasFrameCount, 'texture_bytes': len(atlas)})
    report = {'status': 'passed', 'variants': len(variants), 'logical_frames_checked': checked_frames,
              'checks': ['all original frames preserved', 'exact RGBA5551 pixels', 'original GIF durations preserved',
                         'compact atlas indices in range'], 'textures': rows}
    destination = ROOT / 'build/animation-audit/atlas-report.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + '\n')
    print(f'Compact atlases preserve {checked_frames} original frames and durations across {len(variants)} variants')


if __name__ == '__main__':
    main()
