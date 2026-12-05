"""Fetch and extract HOME originals using the public CDN used by 3DNUS.

Only HOME titles are downloaded. No CIA is installed and no console is changed.
Decrypted resources stay in the ignored assets/home-original directory.
Requires ctrtool from tools/setup_cia_tools.py and OpenSSL.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import urllib.request

from build_assets import ROOT
from build_cia import find_tool

CDN = "http://nus.cdn.c.shop.nintendowifi.net/ccs/download"


def fetch(url, path):
    if not path.is_file():
        with urllib.request.urlopen(url, timeout=30) as response:
            path.write_bytes(response.read())
    return path.read_bytes()


def run(command, **kwargs):
    result = subprocess.run(command, capture_output=True, check=True, **kwargs)
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regions", nargs="+", choices=("USA", "EUR", "JPN"), default=["EUR", "JPN"])
    args = parser.parse_args()
    ctrtool = find_tool("ctrtool")
    openssl = shutil.which("openssl")
    if not openssl:
        parser.error("OpenSSL is required")
    profiles = json.loads((ROOT / "assets/home-profiles.json").read_text())
    for region in args.regions:
        profile = profiles[region]
        cache = ROOT / "build/home-cdn" / region
        cache.mkdir(parents=True, exist_ok=True)
        base = f"{CDN}/{profile['title']}"
        tmd_name = f"tmd.{profile['version']}"
        tmd = fetch(f"{base}/{tmd_name}", cache / tmd_name)
        fetch(f"{base}/cetk", cache / "cetk")
        # The published HOME titles have a single content and RSA-2048 TMD.
        if len(tmd) < 2868 or struct.unpack_from(">I", tmd)[0] != 0x10004 or struct.unpack_from(">H", tmd, 518)[0] != 1:
            raise ValueError("Unexpected HOME metadata")
        content_id, index, _, size = struct.unpack_from(">IHHQ", tmd, 2820)
        encrypted = fetch(f"{base}/{content_id:08x}", cache / f"{content_id:08x}")
        ticket_info = run([ctrtool, str(cache / "cetk")], text=True)
        key = re.search(r"decrypted: ([0-9A-Fa-f]{32})", ticket_info)
        if not key:
            raise ValueError("ctrtool could not decrypt the public HOME ticket")
        content = run([openssl, "enc", "-aes-128-cbc", "-d", "-nopad", "-K", key[1],
                       "-iv", index.to_bytes(16, "big").hex()], input=encrypted)[:size]
        if hashlib.sha256(content).digest() != tmd[2836:2868]:
            raise ValueError("Downloaded HOME content failed its TMD hash")
        ncch = cache / "content.ncch"
        ncch.write_bytes(content)
        run([ctrtool, "--exheader=" + str(cache / "exheader.bin"), "--exefs=" + str(cache / "exefs.bin"),
             "--romfs=" + str(cache / "romfs.bin"), str(ncch)])
        for kind in ("romfs", "exefs"):
            folder = cache / kind
            folder.mkdir(exist_ok=True)
            command = [ctrtool, f"--{kind}dir={folder}"]
            if kind == "exefs":
                command.append("--decompresscode")
            run([*command, str(cache / f"{kind}.bin")])
        extracted = {"code.bin": cache / "exefs/code.bin", "launcher_LZ.bin": cache / "romfs/launcher_LZ.bin"}
        for name, source in extracted.items():
            field = "code_sha256" if name == "code.bin" else "launcher_sha256"
            if hashlib.sha256(source.read_bytes()).hexdigest() != profile[field]:
                raise ValueError(f"Extracted {region} {name} does not match the pinned HOME profile")
        destination = ROOT / "assets/home-original"
        if region != "USA":
            destination /= region
        destination.mkdir(parents=True, exist_ok=True)
        for name, source in extracted.items():
            shutil.copy2(source, destination / name)
        shutil.copy2(cache / "exheader.bin", destination / "exheader.bin")
        print(f"{region}: HOME {profile['version']} originals extracted and hashes verified")


if __name__ == "__main__":
    main()
