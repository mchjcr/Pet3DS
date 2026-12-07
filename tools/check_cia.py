"""Inspect the CIA, verify its packaged executable/resources and check permissions."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from build_cia import ROOT, TITLE_ID, find_tool, hardware_validation
from app_version import app_version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cia", type=Path, default=ROOT / "Pet3DS.cia")
    args = parser.parse_args()
    ctrtool = find_tool("ctrtool")
    manifest = json.loads((ROOT / "build/cia/manifest.json").read_text())
    cia_hash = sha256(args.cia.read_bytes()).hexdigest()
    assert cia_hash == manifest["cia_sha256"], "CIA differs from the build manifest"
    elf = (ROOT / "Pet3DS-UI.elf").read_bytes()
    assert sha256(elf).hexdigest() == manifest["elf_sha256"], "ELF differs from the build manifest"
    assert manifest["display_version"] == app_version(), "Build version differs from the app version"

    with tempfile.TemporaryDirectory(prefix="pet3ds-cia-check-") as directory:
        temp = Path(directory)
        result = subprocess.run([ctrtool, "--verify", "--exheader=" + str(temp / "exheader.bin"),
                                 "--exefs=" + str(temp / "exefs.bin"), "--romfs=" + str(temp / "romfs.bin"),
                                 str(args.cia.resolve())], capture_output=True, text=True, check=True)
        # Homebrew uses test signatures rather than Nintendo signing keys.
        expected_signature_errors = {
            "[ctrtool::CiaProcess ERROR] Signature for Ticket was invalid.",
            "[ctrtool::CiaProcess ERROR] Signature for TitleMetaData was invalid.",
            "[ctrtool::ExHeaderProcess ERROR] Signature for AccessDescriptor was invalid.",
        }
        errors = set(result.stderr.strip().splitlines()) - {""}
        assert errors <= expected_signature_errors, result.stderr
        failures = [line.strip() for line in result.stdout.splitlines() if "(FAIL)" in line]
        assert len(failures) == 3 and all("Signature" in line for line in failures), failures
        assert "RomFS hash: (GOOD)" in result.stdout and "Exheader hash: (GOOD)" in result.stdout
        assert "Level 2: (GOOD)" in result.stdout, "RomFS data integrity check failed"
        assert re.findall(r"TitleVersion:\s+([\d.]+)", result.stdout) == [manifest["version"]]
        title_ids = re.findall(r"TitleId:\s+([0-9a-f]+)", result.stdout)
        assert len(title_ids) == 2 and all(int(value, 16) == TITLE_ID for value in title_ids)

        header = (temp / "exheader.bin").read_bytes()
        assert struct.unpack_from("<Q", header, 0x200)[0] == TITLE_ID
        assert header[0xD] & 2, "Application is not marked for SD installation"
        assert struct.unpack_from("<I", header, 0x1C)[0] == 0x40000
        assert header[0x20F] == 48, "Unexpected main thread priority"
        assert int.from_bytes(header[0x248:0x24F], "little") == 0x8180, "Unexpected filesystem permissions"
        capabilities = struct.unpack_from("<28I", header, 0x370)
        flags = [value for value in capabilities if value & 0xFF800000 == 0xFF000000]
        assert len(flags) == 1 and flags[0] & 0x2000, "New 3DS core 2 worker permission missing"
        services = {header[i:i + 8].rstrip(b"\0").decode("ascii")
                    for i in range(0x250, 0x360, 8) if header[i]}
        assert services == {"APT:U", "ac:u", "am:u", "am:net", "cfg:u", "fs:USER", "gsp::Gpu", "gsp::Lcd", "hid:USER", "ptm:u", "ptm:sysm", "soc:U", "ps:ps"}

        for kind in ("romfs", "exefs"):
            command = [ctrtool, "--" + kind + "dir=" + str(temp / kind)]
            if kind == "exefs":
                command.append("--decompresscode")
            subprocess.run([*command, str(temp / (kind + ".bin"))], capture_output=True, check=True)
        actual = {str(path.relative_to(temp / "romfs")): sha256(path.read_bytes()).hexdigest()
                  for path in (temp / "romfs").rglob("*") if path.is_file()}
        assert actual == manifest["romfs"], "Packaged RomFS differs from the source resources"
        assert (temp / "exefs/icon.bin").read_bytes() == (ROOT / "build/cia/icon.smdh").read_bytes()
        icon = (temp / "exefs/icon.bin").read_bytes()
        launcher_icon = (ROOT / "Pet3DS-UI.smdh").read_bytes()
        assert icon[0x24C0:0x36C0] == launcher_icon[0x24C0:0x36C0], "CIA and 3DSX use different large icons"
        for metadata in (icon, launcher_icon):
            description = metadata[0x288:0x388].decode("utf-16le").split("\0", 1)[0]
            assert description == "HOME Menu pets - v" + app_version(), "Launcher description has the wrong version"
        assert (temp / "exefs/banner.bin").read_bytes() == (ROOT / "build/cia/banner.bnr").read_bytes()

        assert elf[:6] == b"\x7fELF\x01\x01"
        phoff = struct.unpack_from("<I", elf, 28)[0]
        phsize, phcount = struct.unpack_from("<HH", elf, 42)
        expected_code = bytearray()
        segments = []
        for index in range(phcount):
            kind, offset, address, _, size, _, _, _ = struct.unpack_from("<8I", elf, phoff + index * phsize)
            if kind == 1:
                segments.append((address, offset, size))
        assert len(segments) == 3, "Expected text, rodata and data load segments"
        for _, offset, size in sorted(segments):
            expected_code.extend(elf[offset:offset + size])
            expected_code.extend(bytes((-size) % 0x1000))
        assert (temp / "exefs/code.bin").read_bytes() == expected_code, "CIA executable differs from the ELF"

    report = {"status": "passed", "title_id": f"{TITLE_ID:016X}", "version": manifest["version"],
              "display_version": manifest["display_version"],
              "cia_sha256": cia_hash, "resources_verified": len(actual), "services": sorted(services),
              "checks": ["CIA and NCCH content hashes", "RomFS integrity tree", "decompressed code matches ELF",
                         "all RomFS files match build inputs", "SD read/write and AM title-query permissions",
                         "application title ID and release version", "banner and icon", "main thread priority", "256 KiB stack"],
              "signatures": "Homebrew test signatures; requires Luma3DS",
              "hardware_validation": hardware_validation(cia_hash, manifest["version"])}
    destination = ROOT / "build/cia/validation.json"
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print("CIA code,", len(actual), "resources, content hashes, metadata and permissions verified")
    print("Hardware validation:", report["hardware_validation"]["status"])


if __name__ == "__main__":
    main()
