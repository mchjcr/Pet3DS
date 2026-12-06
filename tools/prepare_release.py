"""Package CIA/3DSX builds and generate FBI and Universal-Updater download QRs."""

import argparse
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

    for suffix in (".3dsx", ".smdh"):
        shutil.copy2(ROOT / (APP + suffix), output)
    shutil.copy2(ROOT / "Pet3DS.cia", output)
    shutil.copy2(ROOT / "build/cia/validation.json", output / "CIA-VALIDATION.json")
    shutil.copy2(ROOT / "build/3dsx-validation.json", output / "3DSX-VALIDATION.json")
    shutil.copy2(ROOT / "romfs/home/PET-CREDITS.txt", output)
    shutil.copy2(ROOT / "THIRD_PARTY_NOTICES.md", output)
    installation = (ROOT / "docs/installation.md").read_text()
    installation = installation.replace("](troubleshooting.md)", "](RECOVERY.md)")
    installation = installation.replace("](regions.md)", "](REGIONS.md)")
    installation = installation.replace("](../README.md#compatibility-and-requirements)",
                                        "](" + home + "#compatibility-and-requirements)")
    (output / "INSTALL.md").write_text(installation)
    shutil.copy2(ROOT / "docs/troubleshooting.md", output / "RECOVERY.md")
    shutil.copy2(ROOT / "docs/regions.md", output / "REGIONS.md")
    if (ROOT / "LICENSE").is_file():
        shutil.copy2(ROOT / "LICENSE", output)

    icon_tool = Path(os.environ.get("DEVKITPRO", "/opt/devkitpro")) / "tools/bin/tex3ds"
    subprocess.run([str(icon_tool), "-f", "rgba8", "-z", "auto", "-o",
                    str(output / "Pet3DS.t3x"), str(ROOT / "icon.png")], check=True)
    scripts = [{"type": "downloadFile", "file": downloads + APP + suffix,
                "output": "%3DSX%/" + APP + suffix} for suffix in (".3dsx", ".smdh")]
    scripts.append({"type": "downloadFile", "file": downloads + "PET-CREDITS.txt",
                    "output": "/3ds/Pet3DS/PET-CREDITS.txt"})
    store = {
        "storeInfo": {
            "title": "Pet3DS", "author": args.repository.split("/")[0],
            "description": "Pets for the Nintendo 3DS HOME Menu",
            "file": "Pet3DS.unistore", "url": store_url,
            "version": 3, "revision": int(now.timestamp()),
            "sheet": "Pet3DS.t3x", "sheetURL": downloads + "Pet3DS.t3x",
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
                "preinstall_message": "Requires Luma game patching and HOME USA v30720, EUR v29696, or JPN v31745. Open Pet3DS, choose pets and HOME settings, Apply, then restart. EUR supports pets or battery separately.",
            },
            "Install Pet3DS (.3dsx)": {
                "size": f"{sum((output / (APP + s)).stat().st_size for s in ('.3dsx', '.smdh')) / 1024 / 1024:.1f} MiB",
                "script": scripts,
            },
        }],
    }
    store_text = json.dumps(store, indent=2) + "\n"
    (distribution / "Pet3DS.unistore").write_text(store_text)
    (output / "Pet3DS.unistore").write_text(store_text)

    fbi_url = home + "/releases/latest/download/Pet3DS.cia"
    for name, url in (("download-qr.png", store_url), ("fbi-qr.png", fbi_url)):
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
        qr.add_data(url)
        qr.make(fit=True)
        qr.make_image(fill_color="black", back_color="white").save(images / name)
        shutil.copy2(images / name, output)

    archive = output / ("Pet3DS-" + args.version + ".zip")
    with ZipFile(archive, "w", ZIP_DEFLATED) as package:
        for suffix in (".3dsx", ".smdh"):
            package.write(output / (APP + suffix), "3ds/" + APP + "/" + APP + suffix)
        package.write(output / "Pet3DS.cia", "cias/Pet3DS.cia")
        for name in ("download-qr.png", "fbi-qr.png"):
            package.write(output / name, "images/" + name)
        package.write(output / "PET-CREDITS.txt", "3ds/Pet3DS/PET-CREDITS.txt")
        for name in ("INSTALL.md", "RECOVERY.md", "REGIONS.md", "THIRD_PARTY_NOTICES.md", "LICENSE"):
            if (output / name).is_file():
                package.write(output / name, name)
    sums = [sha256(path.read_bytes()).hexdigest() + "  " + path.name
            for path in sorted(output.iterdir()) if path.is_file()]
    (output / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n")
    print("Release files:", output)
    print("Universal-Updater QR:", images / "download-qr.png")
    print("FBI QR:", images / "fbi-qr.png")
    print("FBI download:", fbi_url)


if __name__ == "__main__":
    main()
