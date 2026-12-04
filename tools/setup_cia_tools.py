"""Install pinned CIA build and inspection tools under the ignored build directory."""

from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build/cia-tools"
BANNER_COMMIT = "16d8c5a0ce02a5e06e64ab42275132fca57c04a2"


def download_tool(name, version, suffix):
    archive_name = f"{name}-v{version}-{suffix}.zip"
    url = f"https://github.com/3DSGuy/Project_CTR/releases/download/{name}-v{version}/{archive_name}"
    archive = OUTPUT / archive_name
    if not archive.is_file():
        with urlopen(url, timeout=60) as response:
            archive.write_bytes(response.read())
    digest = sha256(archive.read_bytes()).hexdigest()
    if name == "makerom" and suffix == "macos_arm64":
        if digest != "ea222647bf362d1aa0d8b7570dc65e7968ce6b3d7b103e9cc815a99698d930e0":
            raise SystemExit("Makerom archive checksum mismatch")
    with ZipFile(archive) as package:
        member = next(p for p in package.namelist() if Path(p).name == name)
        binary = OUTPUT / name
        binary.write_bytes(package.read(member))
        binary.chmod(0o755)
    print("Installed", name, version)
    return {"url": url, "sha256": digest}


def main():
    system, machine = platform.system(), platform.machine().lower()
    suffix = {("Darwin", "arm64"): "macos_arm64", ("Darwin", "x86_64"): "macos_x86_64",
              ("Linux", "x86_64"): "ubuntu_x86_64"}.get((system, machine))
    if not suffix:
        raise SystemExit("Install makerom, bannertool and ctrtool manually on this platform; see docs/building-cia.md")
    for command in ("git", "cc", "c++"):
        if not shutil.which(command):
            raise SystemExit("Missing build dependency: " + command)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest = {"makerom": download_tool("makerom", "0.19.0", suffix),
                "ctrtool": download_tool("ctrtool", "1.3.0", suffix)}

    source = OUTPUT / "bannertool-src"
    if not source.exists():
        subprocess.run(["git", "clone", "--depth", "1", "--branch", "1.2.0",
                        "https://github.com/diasurgical/bannertool.git", str(source)], check=True)
    commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if commit != BANNER_COMMIT:
        raise SystemExit("Unexpected bannertool source revision: " + commit)
    # The original build system predates Apple Silicon. Compile the unchanged
    # portable sources with the host compiler, without depending on that system.
    objects = []
    for path in sorted(source.glob("source/**/*.c")):
        target = OUTPUT / (path.stem + ".o")
        subprocess.run(["cc", "-O2", "-w", "-c", str(path), "-o", str(target)], check=True)
        objects.append(str(target))
    subprocess.run(["c++", "-std=c++11", "-O2", "-w", "-DVERSION_MAJOR=1",
                    "-DVERSION_MINOR=2", "-DVERSION_MICRO=0",
                    *map(str, sorted(source.glob("source/**/*.cpp"))), *objects,
                    "-lm", "-o", str(OUTPUT / "bannertool")], check=True)
    manifest["bannertool"] = {"repository": "https://github.com/diasurgical/bannertool",
                             "commit": commit, "version": "1.2.0"}
    (OUTPUT / "tools.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("CIA tools ready:", OUTPUT)


if __name__ == "__main__":
    main()
