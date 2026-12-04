"""Native resource helpers reused from the local Laucher3DS project."""

from collections import defaultdict, deque

from dataclasses import dataclass

from pathlib import PurePosixPath

import struct

TEXTURE = "PetDogAtlas.bclim"

def decompress_lz11(data):
    if len(data) < 4 or data[0] != 0x11:
        raise ValueError("Expected LZ11 header")
    size = int.from_bytes(data[1:4], "little")
    position = 4
    if size == 0:
        size = struct.unpack_from("<I", data, position)[0]
        position += 4
    if size > 64 * 1024 * 1024:
        raise ValueError("LZ11 resource exceeds supported size")
    output = bytearray()
    while len(output) < size:
        flags = data[position]
        position += 1
        for bit in range(7, -1, -1):
            if len(output) == size:
                break
            if not flags & (1 << bit):
                output.append(data[position])
                position += 1
                continue
            first = data[position]
            position += 1
            length = first >> 4
            if length == 0:
                second, third = data[position:position + 2]
                position += 2
                length = ((first & 15) << 4 | second >> 4) + 17
                distance = ((second & 15) << 8 | third) + 1
            elif length == 1:
                second, third, fourth = data[position:position + 3]
                position += 3
                length = ((first & 15) << 12 | second << 4 | third >> 4) + 273
                distance = ((third & 15) << 8 | fourth) + 1
            else:
                length += 1
                distance = ((first & 15) << 8 | data[position]) + 1
                position += 1
            if distance > len(output) or len(output) + length > size:
                raise ValueError("Invalid LZ11 back reference")
            for _ in range(length):
                output.append(output[-distance])
    return bytes(output)

def compress_lz11(data):
    if not 0 < len(data) < 0x1000000:
        raise ValueError("Unsupported LZ11 resource size")
    output = bytearray((len(data) << 8 | 0x11).to_bytes(4, "little"))
    matches = defaultdict(deque)
    position = 0
    while position < len(data):
        flag_position = len(output)
        output.append(0)
        for bit in range(7, -1, -1):
            if position == len(data):
                break
            candidates = matches[data[position:position + 3]]
            while candidates and position - candidates[0] > 4096:
                candidates.popleft()
            best_length = 0
            best_distance = 0
            maximum = min(65808, len(data) - position)
            for candidate in list(candidates)[-64:][::-1]:
                length = 0
                while length < maximum and data[candidate + length] == data[position + length]:
                    length += 1
                if length > best_length:
                    best_length = length
                    best_distance = position - candidate
                if best_length == maximum:
                    break
            consumed = 1
            if best_length >= 3:
                output[flag_position] |= 1 << bit
                distance = best_distance - 1
                if best_length <= 16:
                    output.extend(((best_length - 1) << 4 | distance >> 8, distance & 255))
                elif best_length <= 272:
                    length = best_length - 17
                    output.extend((length >> 4, (length & 15) << 4 | distance >> 8, distance & 255))
                else:
                    length = best_length - 273
                    output.extend((0x10 | length >> 12, length >> 4 & 255,
                                   (length & 15) << 4 | distance >> 8, distance & 255))
                consumed = best_length
            else:
                output.append(data[position])
            for offset in range(consumed):
                matches[data[position + offset:position + offset + 3]].append(position + offset)
            position += consumed
    return bytes(output)

@dataclass(frozen=True)
class ArchiveEntry:
    name: str
    offset: int
    size: int
    table_index: int

def darc_entries(data):
    if data[:4] != b"darc" or data[4:6] != b"\xff\xfe":
        raise ValueError("Expected little-endian DARC archive")
    size, table, table_size, data_offset = struct.unpack_from("<4I", data, 12)
    if size != len(data) or not 28 <= table < data_offset <= size:
        raise ValueError("Invalid DARC header")
    count = struct.unpack_from("<I", data, table + 8)[0]
    names_offset = table + count * 12
    if names_offset > table + table_size or table + table_size > data_offset:
        raise ValueError("Invalid DARC file table")
    directories = []
    entries = []
    for index in range(count):
        field, offset, size = struct.unpack_from("<3I", data, table + index * 12)
        name_offset = names_offset + (field & 0xffffff)
        name_end = name_offset
        while data[name_end:name_end + 2] != b"\0\0":
            name_end += 2
            if name_end >= table + table_size:
                raise ValueError("Unterminated DARC filename")
        name = data[name_offset:name_end].decode("utf-16le")
        if "/" in name or "\\" in name or name == "..":
            raise ValueError("Invalid DARC filename")
        while directories and index >= directories[-1][1]:
            directories.pop()
        if field >> 24 == 1:
            if name not in ("", "."):
                directories.append((name, size))
        else:
            path = str(PurePosixPath(*(item[0] for item in directories), name))
            if offset < data_offset or offset + size > len(data):
                raise ValueError(f"Invalid bounds for {path}")
            entries.append(ArchiveEntry(path, offset, size, index))
    return entries

def clyt_sections(data):
    if data[:4] != b"CLYT" or data[4:6] != b"\xff\xfe":
        raise ValueError("Expected little-endian CLYT layout")
    header_size = struct.unpack_from("<H", data, 6)[0]
    file_size = struct.unpack_from("<I", data, 12)[0]
    count = struct.unpack_from("<H", data, 16)[0]
    if file_size != len(data):
        raise ValueError("Invalid CLYT file size")
    position = header_size
    sections = []
    for _ in range(count):
        kind, size = struct.unpack_from("<4sI", data, position)
        if size < 8 or position + size > len(data):
            raise ValueError("Invalid CLYT section")
        sections.append((kind.decode("ascii"), position, size))
        position += size
    if position != len(data):
        raise ValueError("CLYT sections do not cover the layout")
    return sections

def clyt_panes(data):
    parents = []
    previous = None
    panes = []
    for kind, offset, size in clyt_sections(data):
        if kind == "pas1":
            parents.append(previous)
        elif kind == "pae1":
            parents.pop()
        elif kind in ("pan1", "pic1", "txt1", "wnd1", "bnd1", "prt1"):
            name = data[offset + 12:offset + 28].split(b"\0")[0].decode("ascii")
            panes.append({
                "name": name, "kind": kind, "offset": offset, "size": size,
                "parent": parents[-1] if parents else None,
                "flags": data[offset + 8], "origin": data[offset + 9],
                "alpha": data[offset + 10],
                "position": struct.unpack_from("<3f", data, offset + 36),
                "rotation": struct.unpack_from("<3f", data, offset + 48),
                "scale": struct.unpack_from("<2f", data, offset + 60),
                "dimensions": struct.unpack_from("<2f", data, offset + 68),
            })
            previous = name
    return panes

def layout_sections(data):
    return [(kind, bytearray(data[offset:offset + size])) for kind, offset, size in clyt_sections(data)]

def section_for(sections, name):
    return next(data for kind, data in sections if kind == name)

def pane_section(sections, name):
    return next(data for kind, data in sections if kind in ("pan1", "pic1", "txt1", "wnd1", "bnd1")
                and data[12:28].split(b"\0")[0].decode() == name)

def materials(section):
    count = struct.unpack_from("<I", section, 8)[0]
    offsets = struct.unpack_from(f"<{count}I", section, 12) + (len(section),)
    return [bytearray(section[offsets[i]:offsets[i + 1]]) for i in range(count)]

def add_material(sections, source, name):
    material_section = section_for(sections, "mat1")
    entries = materials(material_section)
    material = bytearray(source)
    material[:20] = name.encode().ljust(20, b"\0")
    index = len(entries)
    entries.append(material)
    output = bytearray(b"mat1" + bytes(4) + struct.pack("<I", len(entries)) + bytes(4 * len(entries)))
    for i, entry in enumerate(entries):
        struct.pack_into("<I", output, 12 + i * 4, len(output))
        output.extend(entry)
    struct.pack_into("<I", output, 4, len(output))
    material_section[:] = output
    return index

def picture(template, name, material, position, dimensions, color, origin=4):
    pane = bytearray(template)
    pane[8:12] = bytes((1, origin, 255, 0))
    pane[12:28] = name.encode().ljust(16, b"\0")
    struct.pack_into("<3f", pane, 36, *position, 0)
    struct.pack_into("<3f", pane, 48, 0, 0, 0)
    struct.pack_into("<2f", pane, 60, 1, 1)
    struct.pack_into("<2f", pane, 68, *dimensions)
    pane[76:92] = bytes(color) * 4
    struct.pack_into("<H", pane, 92, material)
    return ("pic1", pane)

def rebuild_layout(header, sections):
    output = bytearray(header[:20])
    for _, section in sections:
        output.extend(section)
    struct.pack_into("<I", output, 12, len(output))
    struct.pack_into("<H", output, 16, len(sections))
    clyt_sections(output)
    clyt_panes(output)
    return bytes(output)

def append_texture(sections, filename):
    textures = section_for(sections, "txl1")
    count = struct.unpack_from("<I", textures, 8)[0]
    names = []
    for index in range(count):
        offset = 12 + struct.unpack_from("<I", textures, 12 + index * 4)[0]
        names.append(textures[offset:textures.index(0, offset)].decode())
    assert filename not in names
    names.append(filename)
    result = bytearray(b"txl1" + bytes(4) + struct.pack("<I", len(names)) + bytes(4 * len(names)))
    for index, name in enumerate(names):
        struct.pack_into("<I", result, 12 + index * 4, len(result) - 12)
        result.extend(name.encode() + b"\0")
    result.extend(bytes((-len(result)) % 4))
    struct.pack_into("<I", result, 4, len(result))
    textures[:] = result
    return count

def footer_pet(layout, native_upper):
    sections = layout_sections(layout)
    reference = layout_sections(native_upper)
    template = pane_section(reference, "P_Home_00")
    material = materials(section_for(reference, "mat1"))[struct.unpack_from("<H", template, 92)[0]]
    assert len(material) == 80 and struct.unpack_from("<I", material, 48)[0] == 0x15
    texture_index = append_texture(sections, TEXTURE)
    material[20:28] = bytes(4) + bytes((255,)) * 4
    struct.pack_into("<HBB", material, 52, texture_index, 0, 0)
    mat_index = add_material(sections, material, "PetDogRGBA")
    root = bytearray(pane_section(sections, "RootPane"))
    root[12:28] = b"N_PetRoot".ljust(16, b"\0")
    struct.pack_into("<3f", root, 36, 0, -110, 0)
    struct.pack_into("<2f", root, 68, 32, 20)
    state = bytearray(root)
    state[12:28] = b"N_PetState".ljust(16, b"\0")
    state[8] = 0
    struct.pack_into("<3f", state, 36, 1, 0, 0)
    struct.pack_into("<3f", state, 48, 0, 0, 0)
    struct.pack_into("<2f", state, 60, 0, 0)
    struct.pack_into("<2f", state, 68, 0, 0)
    _, dog = picture(template, "P_PetDog", mat_index, (0, 0), (32, 20), (255, 255, 255, 255))
    assert len(dog) == 128 and dog[94] == 1
    struct.pack_into("<8f", dog, 96, 0, 1, .125, 1, 0, .6875, .125, .6875)
    additions = [("pan1", root), ("pas1", bytearray(b"pas1\x08\0\0\0")),
                 ("pic1", dog), ("pan1", state), ("pae1", bytearray(b"pae1\x08\0\0\0"))]
    # The native action scene animates separately; the pet stays at the footer.
    last = max(i for i, (kind, _) in enumerate(sections) if kind == "pae1")
    sections[last:last] = additions
    return rebuild_layout(layout, sections)

def archive_with_extra_files(original, files):
    """Build a DARC table containing all original paths plus new texture files."""
    tree = {}
    for path in files:
        node = tree
        parts = path.split("/")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = path
    nodes = []

    def visit(name, value, parent):
        index = len(nodes)
        nodes.append([name, value, parent, 0])
        if isinstance(value, dict):
            for child, content in value.items():
                visit(child, content, index)
            nodes[index][3] = len(nodes)

    visit("", tree, 0)
    table = bytearray(12 * len(nodes))
    names = bytearray()
    for index, (name, value, parent, end) in enumerate(nodes):
        name_offset = len(names)
        names.extend(name.encode("utf-16le") + b"\0\0")
        struct.pack_into("<3I", table, index * 12,
                         name_offset | (0x01000000 if isinstance(value, dict) else 0),
                         parent if isinstance(value, dict) else 0, end)
    header = bytearray(original[:28])
    table_size = len(table) + len(names)
    data_offset = (28 + table_size + 127) & ~127
    result = header + table + names
    result.extend(bytes(data_offset - len(result)))
    for index, (_, value, _, _) in enumerate(nodes):
        if isinstance(value, dict):
            continue
        result.extend(bytes((-len(result)) % 128))
        data = files[value]
        struct.pack_into("<2I", result, 28 + index * 12 + 4, len(result), len(data))
        result.extend(data)
    struct.pack_into("<4I", result, 12, len(result), 28, table_size, data_offset)
    entries = darc_entries(result)
    assert {entry.name for entry in entries} == files.keys()
    for entry in entries:
        assert result[entry.offset:entry.offset + entry.size] == files[entry.name]
    return bytes(result)
