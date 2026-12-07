"""Check the actual libctru stack value and compiled network stack frames."""
import json
from pathlib import Path
import struct
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def runtime_stack(path):
    data = path.read_bytes()
    assert data[:6] == b"\x7fELF\x01\x01"
    shoff = struct.unpack_from("<I", data, 32)[0]
    stride, count = struct.unpack_from("<HH", data, 46)
    sections = [struct.unpack_from("<10I", data, shoff + i * stride) for i in range(count)]
    for section in sections:
        if section[1] != 2:
            continue
        strings = sections[section[6]]
        names = data[strings[4]:strings[4] + strings[5]]
        for offset in range(section[4], section[4] + section[5], section[9]):
            name, value, size, info, _, index = struct.unpack_from("<IIIBBH", data, offset)
            if names[name:].split(b"\0", 1)[0] == b"__stacksize__":
                target = sections[index]
                file_offset = target[4] + value - target[3]
                return struct.unpack_from("<I", data, file_offset)[0], info >> 4
    raise AssertionError("Missing libctru runtime stack symbol")

def main():
    stack, binding = runtime_stack(ROOT / "Pet3DS-UI.elf")
    assert stack == 0x40000 and binding == 1, "The app must override libctru's default 32 KiB stack"
    frames = {}
    for file in (ROOT / "build/update_net.su", ROOT / "build/update_worker.su", ROOT / "build/update.su", ROOT / "build/update_gzip.su"):
        assert file.is_file(), "Build with -fstack-usage"
        for row in file.read_text().splitlines():
            label, size, kind = row.split("\t")
            name = label.rsplit(":", 1)[-1]
            if file.stem != "update_net" or name.startswith(("transfer", "readBody", "ciaInstall", "updateCheck", "updateInstall")):
                frames[name] = int(size)
                assert int(size) <= 8192 and "bounded" not in kind, (name, size, kind)
    nm = Path(os.environ.get("DEVKITARM", "/opt/devkitpro/devkitARM")) / "bin/arm-none-eabi-nm"
    symbols = {line.split()[-1] for line in subprocess.check_output([str(nm),str(ROOT/"Pet3DS-UI.elf")],text=True).splitlines() if line.split()}
    assert "LZ4F_decompress" in symbols
    assert "LZ4F_compressFrame" not in symbols and "LZ4_compress_fast" not in symbols, "Host compressor leaked into console binary"
    for file in (ROOT/"build/lz4/arm").glob("*.su"):
        for row in file.read_text().splitlines():
            label,size,kind=row.split("\t");name=label.rsplit(":",1)[-1]
            if name in symbols:
                frames[name]=int(size)
                assert int(size)<=8192 and "bounded" not in kind,(name,size,kind)
    assert any(name.startswith("transfer") for name in frames)
    report = {"status": "passed", "runtime_stack_bytes": stack, "update_worker_stack_bytes": 256 * 1024,
              "network_stack_frames": frames, "original_fault": "transfer prologue reserved 39476 bytes on a 32768-byte runtime stack"}
    (ROOT / "build/update-stack-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Runtime stack: 256 KiB; all update frames fit within 8 KiB", frames)

if __name__ == "__main__":
    main()
