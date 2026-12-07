"""Verify package resources remain stable when the generated tree changes."""
from pathlib import Path
import tempfile
from stage_romfs import snapshot

def main():
    with tempfile.TemporaryDirectory(prefix="pet3ds-stage-check-") as directory:
        root = Path(directory)
        source = root / "generated"
        source.mkdir()
        (source / "ui").mkdir()
        (source / "ui/thumbnails.t3x").write_bytes(b"texture")
        (source / "ui/thumbnails 2.t3x").write_bytes(b"stale-conflict")
        (source / ".DS_Store").write_bytes(b"desktop-metadata")
        (source / "fish_2.p3dp").write_bytes(b"legitimate-numbered-asset")
        destination = root / "package/current"
        hashes = snapshot(source, destination)
        assert set(hashes) == {"ui/thumbnails.t3x", "fish_2.p3dp"}
        (source / "ui/thumbnails.t3x").write_bytes(b"changed-after-3dsx-build")
        (source / "ui/thumbnails 3.t3x").write_bytes(b"another-conflict")
        assert (destination / "ui/thumbnails.t3x").read_bytes() == b"texture"
        assert not (destination / "ui/thumbnails 3.t3x").exists()
        next_hashes = snapshot(source, destination)
        assert next_hashes["ui/thumbnails.t3x"] != hashes["ui/thumbnails.t3x"]
        assert (destination / "ui/thumbnails.t3x").read_bytes() == b"changed-after-3dsx-build"
    print("Shared snapshot ignores conflict copies and remains stable across generated-tree changes")

if __name__ == "__main__":
    main()
