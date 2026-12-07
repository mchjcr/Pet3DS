"""Package CIA/3DSX builds and generate FBI and Universal-Updater download QRs."""

import argparse
import gzip
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

import qrcode

ROOT = Path(__file__).resolve().parents[1]
APP = "Pet3DS-UI"


def write_update_gzip(output):
    for name in ("Pet3DS.cia", APP + ".3dsx"):
        data = (output / name).read_bytes()
        if not data or len(data) > 64 * 1024 * 1024:
            raise ValueError("Executable exceeds updater limits: " + name)
        compressed = gzip.compress(data, compresslevel=6, mtime=0)
        if len(compressed) >= len(data):
            raise ValueError("Compressed update does not reduce download size: " + name)
        if gzip.decompress(compressed) != data:
            raise ValueError("Compressed update roundtrip failed: " + name)
        (output / (name + ".gz")).write_bytes(compressed)


def write_update_lz4(output):
    from update_lz4_pack import pack
    for name in ("Pet3DS.cia", APP + ".3dsx"):
        pack(output / name, output / (name + ".lz4"))


def write_update_manifest(output, version, compressed=False):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", version):
        return False
    lines = ["PET3DS-UPDATE " + ("3" if compressed == "lz4" else "2" if compressed else "1"), "version " + version[1:]]
    assets = [("cia", "Pet3DS.cia"), ("3dsx", APP + ".3dsx"), ("smdh", APP + ".smdh")]
    if compressed == "lz4":
        assets += [("cia-lz4", "Pet3DS.cia.lz4"), ("3dsx-lz4", APP + ".3dsx.lz4")]
    elif compressed:
        assets += [("cia-gzip", "Pet3DS.cia.gz"), ("3dsx-gzip", APP + ".3dsx.gz")]
    for key, name in assets:
        data = (output / name).read_bytes()
        if not data or len(data) > 64 * 1024 * 1024:
            raise ValueError(f"{name} exceeds the internal updater's supported size")
        lines.append(f"{key} {len(data)} {sha256(data).hexdigest()}")
    (output / "Pet3DS-update.txt").write_text("\n".join(lines) + "\n")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default="mchjcr/Pet3DS")
    parser.add_argument("--version", required=True, help="Release tag, for example v1.0.0")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repository):
        parser.error("Repository must be owner/name")
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", args.version):
        parser.error("Version must be a semantic version tag, for example v1.0.0")

    for name in (APP + ".3dsx", APP + ".smdh", "Pet3DS.cia", "romfs/home/PET-CREDITS.txt",
                 "build/cia/validation.json", "build/3dsx-validation.json"):
        if not (ROOT / name).is_file():
            parser.error("Missing " + name + "; run make cia and tools/check_cia.py first")

    validation = json.loads((ROOT / "build/cia/validation.json").read_text())
    if validation["status"] != "passed" or validation["version"] != args.version[1:].split("-")[0]:
        parser.error("CIA validation version does not match the release tag")
    if validation.get("display_version", validation["version"]) != args.version[1:]:
        parser.error("Release tag must match the app version in include/app_version.h; update it and rebuild")
    if validation["cia_sha256"] != sha256((ROOT / "Pet3DS.cia").read_bytes()).hexdigest():
        parser.error("CIA has changed since validation; rerun tools/check_cia.py")
    launcher_validation = json.loads((ROOT / "build/3dsx-validation.json").read_text())
    if launcher_validation["status"] != "passed" or launcher_validation["version"] != validation["version"] or \
            launcher_validation["3dsx_sha256"] != sha256((ROOT / (APP + ".3dsx")).read_bytes()).hexdigest() or \
            launcher_validation["cia_sha256"] != validation["cia_sha256"]:
        parser.error("3DSX validation does not match the current release; run tools/check_3dsx.py")

    output = ROOT / "build/releases" / args.version
    if output.exists():
        parser.error("Output already exists: " + str(output))
    output.mkdir(parents=True)
    distribution = ROOT / "distribution"
    images = ROOT / "docs/images"
    distribution.mkdir(exist_ok=True)
    images.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    home = "https://github.com/" + args.repository
    downloads = home + "/releases/download/" + args.version + "/"
    store_url = "https://raw.githubusercontent.com/" + args.repository + "/main/distribution/Pet3DS.unistore"

    shutil.copy2(ROOT / (APP + ".3dsx"), output)
    shutil.copy2(ROOT / "Pet3DS.cia", output)
    shutil.copy2(ROOT / (APP + ".smdh"), output)
    # The in-app updater reads this fixed, bounded format from latest/download,
    # then downloads immutable versioned assets and checks their hashes.
    write_update_manifest(output, args.version)
    write_update_gzip(output)
    write_update_lz4(output)
    internal = output / "validation"
    internal.mkdir()
    shutil.copy2(ROOT / "build/cia/validation.json", internal / "CIA-VALIDATION.json")
    shutil.copy2(ROOT / "build/3dsx-validation.json", internal / "3DSX-VALIDATION.json")
    installation = (ROOT / "docs/installation.md").read_text()
    installation = installation.replace("](troubleshooting.md)", "](RECOVERY.md)")
    installation = installation.replace("](regions.md)", "](REGIONS.md)")
    installation = installation.replace("](updates.md)", "](UPDATES.md)")
    installation = installation.replace("](luma-home-reload.md)", "](HOME-RELOAD.md)")
    installation = installation.replace("](../README.md#compatibility-and-requirements)",
                                        "](" + home + "#compatibility-and-requirements)")
    # UniStore infrastructure lives at immutable source-tag URLs, keeping the
    # release's visible downloads focused on installation files.
    metadata_url = "https://raw.githubusercontent.com/" + args.repository + "/" + args.version + "/distribution/"
    shutil.copy2(ROOT / (APP + ".smdh"), distribution / (APP + ".smdh"))
    icon_tool = Path(os.environ.get("DEVKITPRO", "/opt/devkitpro")) / "tools/bin/tex3ds"
    subprocess.run([str(icon_tool), "-f", "rgba8", "-z", "auto", "-o",
                    str(distribution / "Pet3DS.t3x"), str(ROOT / "icon.png")], check=True)
    scripts = [{"type": "downloadFile", "file": downloads + APP + ".3dsx",
                "output": "%3DSX%/" + APP + ".3dsx"},
               {"type": "downloadFile", "file": metadata_url + APP + ".smdh",
                "output": "%3DSX%/" + APP + ".smdh"}]
    store = {
        "storeInfo": {
            "title": "Pet3DS", "author": args.repository.split("/")[0],
            "description": "Pets for the Nintendo 3DS HOME Menu",
            "file": "Pet3DS.unistore", "url": store_url,
            "version": 3, "revision": int(now.timestamp()),
            "sheet": "Pet3DS.t3x", "sheetURL": metadata_url + "Pet3DS.t3x",
        },
        "storeContent": [{
            "info": {
                "title": "Pet3DS", "author": args.repository.split("/")[0],
                "description": "Choose up to three animated pets for both HOME screens.",
                "version": args.version, "last_updated": now.strftime("%Y-%m-%d at %H:%M (UTC)"),
                "console": ["3DS"], "category": ["utility"],
                "icon_index": 0, "sheet_index": 0,
                "installed_files": ["%3DSX%/" + APP + ".3dsx"],
                "wiki": home + "/blob/main/docs/installation.md",
                "preinstall_message": "Requires Luma game patching and HOME USA v30720, EUR v29696, or JPN v31745. Apply, then Restart console when HOME code changes. Later pet-only changes use Return to HOME on reviewed Luma versions. EUR supports pets or battery separately.",
            },
            "Install Pet3DS (.3dsx)": {
                "size": f"{sum((ROOT / (APP + s)).stat().st_size for s in ('.3dsx', '.smdh')) / 1024 / 1024:.1f} MiB",
                "script": scripts,
            },
        }],
    }
    store_text = json.dumps(store, indent=2) + "\n"
    (distribution / "Pet3DS.unistore").write_text(store_text)
    (output / "Pet3DS.unistore").write_text(store_text)

    fbi_url = home + "/releases/latest/download/Pet3DS.cia"
    legacy_qrs = {"download-qr.png": "3b93febdea004c1a3eb2956c81592ce6ec9ebac56f9fab5565cad12d64b923aa",
                  "fbi-qr.png": "dffa0123abce22694fa962a59d7fd45dc7f390031c384a3cdf5f26a5006f1544"}
    for name, url in (("download-qr.png", store_url), ("fbi-qr.png", fbi_url)):
        if args.repository == "mchjcr/Pet3DS":
            if not (images / name).is_file() or sha256((images / name).read_bytes()).hexdigest() != legacy_qrs[name]:
                parser.error("Restore the original QR image before packaging: " + name)
        else:
            qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
            qr.add_data(url)
            qr.make(fit=True)
            qr.make_image(fill_color="black", back_color="white").save(images / name)
        shutil.copy2(images / name, output)

    archive = output / ("Pet3DS-" + args.version + ".zip")
    with ZipFile(archive, "w", ZIP_DEFLATED) as package:
        for suffix in (".3dsx", ".smdh"):
            package.write(ROOT / (APP + suffix), "3ds/" + APP + "/" + APP + suffix)
        package.write(output / "Pet3DS.cia", "cias/Pet3DS.cia")
        for name in ("download-qr.png", "fbi-qr.png"):
            package.write(output / name, "images/" + name)
        package.write(ROOT / "romfs/home/PET-CREDITS.txt", "3ds/Pet3DS/PET-CREDITS.txt")
        package.writestr("INSTALL.md", installation)
        package.write(ROOT / "docs/troubleshooting.md", "RECOVERY.md")
        package.write(ROOT / "docs/regions.md", "REGIONS.md")
        updates = (ROOT / "docs/updates.md").read_text().replace("](luma-home-reload.md)", "](HOME-RELOAD.md)")
        updates = updates.replace("](updater-development.md)", "](" + home + "/blob/" + args.version + "/docs/updater-development.md)")
        package.writestr("UPDATES.md", updates)
        package.write(ROOT / "docs/luma-home-reload.md", "HOME-RELOAD.md")
        package.write(ROOT / "assets/update/MBEDTLS-LICENSE.txt", "LICENSES/MBEDTLS.txt")
        package.write(ROOT / "assets/update/MPL-LICENSE.txt", "LICENSES/MPL.txt")
        package.write(ROOT / "assets/update/JSMN-LICENSE.txt", "LICENSES/JSMN.txt")
        package.write(ROOT / "assets/update/ZLIB-LICENSE.txt", "LICENSES/ZLIB.txt")
        package.write(ROOT / "assets/update/LZ4-LICENSE.txt", "LICENSES/LZ4.txt")
        for name in ("THIRD_PARTY_NOTICES.md", "LICENSE"):
            if (ROOT / name).is_file():
                package.write(ROOT / name, name)
    sums = [sha256(path.read_bytes()).hexdigest() + "  " + path.name
            for path in sorted(output.iterdir()) if path.is_file()]
    (internal / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n")
    print("Release files:", output)
    print("Universal-Updater QR:", images / "download-qr.png")
    print("FBI QR:", images / "fbi-qr.png")
    print("FBI download:", fbi_url)


if __name__ == "__main__":
    main()
