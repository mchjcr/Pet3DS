"""Check installation assets, UniStore dependencies and legacy QRs before upload."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from prepare_release import APP, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--repository", default="mchjcr/Pet3DS")
    args = parser.parse_args()
    output = ROOT / "build/releases" / args.version
    expected = {"Pet3DS.cia", APP + ".3dsx", "Pet3DS-" + args.version + ".zip",
                "Pet3DS.unistore", "fbi-qr.png", "download-qr.png", APP + ".smdh"}
    if "-" not in args.version:
        expected.add("Pet3DS-update.txt")
    compressed = any((output / name).exists() for name in ("Pet3DS.cia.gz", APP + ".3dsx.gz"))
    if compressed:
        expected.update(("Pet3DS.cia.gz", APP + ".3dsx.gz"))
    lz4 = any((output / name).exists() for name in ("Pet3DS.cia.lz4", APP + ".3dsx.lz4"))
    if lz4:
        expected.update(("Pet3DS.cia.lz4", APP + ".3dsx.lz4"))
        from update_lz4_pack import pack
        # Packer independently decodes and compares its result before writing.
        for name in ("Pet3DS.cia", APP + ".3dsx"):
            temporary = output / (name + ".roundtrip")
            try: assert pack(output / name, temporary) == (output / (name + ".lz4")).read_bytes()
            finally: temporary.unlink(missing_ok=True)
    assert {p.name for p in output.iterdir() if p.is_file()} == expected
    cia = json.loads((output / "validation/CIA-VALIDATION.json").read_text())
    launcher = json.loads((output / "validation/3DSX-VALIDATION.json").read_text())
    assert cia["status"] == launcher["status"] == "passed"
    assert cia["display_version"] == launcher["display_version"] == args.version[1:]
    assert sha256((output / "Pet3DS.cia").read_bytes()).hexdigest() == cia["cia_sha256"]
    assert sha256((output / (APP + ".3dsx")).read_bytes()).hexdigest() == launcher["3dsx_sha256"]
    if compressed:
        for name in ("Pet3DS.cia", APP + ".3dsx"):
            raw = (output / name).read_bytes()
            packed = (output / (name + ".gz")).read_bytes()
            assert len(packed) < len(raw) and gzip.decompress(packed) == raw
    if "-" not in args.version:
        lines = (output / "Pet3DS-update.txt").read_text().splitlines()
        assert lines[:2] == ["PET3DS-UPDATE 1", "version " + args.version[1:]]
        for line, name in zip(lines[2:], ("Pet3DS.cia", APP + ".3dsx", APP + ".smdh"), strict=True):
            _, size, digest = line.split()
            data = (output / name).read_bytes()
            assert int(size) == len(data) and digest == sha256(data).hexdigest()
    store = json.loads((output / "Pet3DS.unistore").read_text())
    root_url = "https://github.com/" + args.repository
    raw_url = "https://raw.githubusercontent.com/" + args.repository
    metadata = raw_url + "/" + args.version + "/distribution/"
    assert store["storeInfo"]["url"] == raw_url + "/main/distribution/Pet3DS.unistore"
    assert store["storeInfo"]["sheetURL"] == metadata + "Pet3DS.t3x"
    assert (ROOT / "distribution/Pet3DS.t3x").stat().st_size > 0
    entry = store["storeContent"][0]
    assert entry["info"]["version"] == args.version
    assert entry["Install Pet3DS (.3dsx)"]["script"] == [
        {"type": "downloadFile", "file": root_url + "/releases/download/" + args.version + "/" + APP + ".3dsx",
         "output": "%3DSX%/" + APP + ".3dsx"},
        {"type": "downloadFile", "file": metadata + APP + ".smdh", "output": "%3DSX%/" + APP + ".smdh"}]
    with ZipFile(output / ("Pet3DS-" + args.version + ".zip")) as archive:
        assert archive.testzip() is None
        assert archive.read("cias/Pet3DS.cia") == (output / "Pet3DS.cia").read_bytes()
        assert archive.read("3ds/" + APP + "/" + APP + ".3dsx") == (output / (APP + ".3dsx")).read_bytes()
        assert archive.read("3ds/" + APP + "/" + APP + ".smdh") == (ROOT / "distribution" / (APP + ".smdh")).read_bytes()
        assert archive.read("3ds/Pet3DS/PET-CREDITS.txt") == (ROOT / "romfs/home/PET-CREDITS.txt").read_bytes()
        for name in ("INSTALL.md", "RECOVERY.md", "REGIONS.md", "UPDATES.md", "HOME-RELOAD.md", "LICENSES/MBEDTLS.txt", "LICENSES/MPL.txt", "LICENSES/JSMN.txt", "LICENSE", "THIRD_PARTY_NOTICES.md"):
            assert archive.read(name)
        if compressed:
            assert archive.read("LICENSES/ZLIB.txt") == (ROOT / "assets/update/ZLIB-LICENSE.txt").read_bytes()
        if lz4:
            assert archive.read("LICENSES/LZ4.txt") == (ROOT / "assets/update/LZ4-LICENSE.txt").read_bytes()
        for name in ("fbi-qr.png", "download-qr.png"):
            assert archive.read("images/" + name) == (output / name).read_bytes()
    if args.repository == "mchjcr/Pet3DS":
        for name in ("fbi-qr.png", "download-qr.png"):
            original = subprocess.check_output(["git", "show", "v1.0.4:docs/images/" + name], cwd=ROOT)
            assert (output / name).read_bytes() == original
    print("Installation assets, update manifest, ZIP, UniStore dependencies and legacy QR images passed")


if __name__ == "__main__":
    main()
