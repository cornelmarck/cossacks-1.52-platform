#!/usr/bin/env python3
"""Verify and unpack the game data downloaded from the private R2 bucket.

Usage: unpack_game_data.py <parts-dir> <dest-dir>

<parts-dir> holds cossacks152-data.tar.zst.part-* and SHA256SUMS (one version folder of the
data bucket). Every part and the joined archive are checked against SHA256SUMS, then the
archive's data/ folder is extracted to <dest-dir>/data.

Needs Python 3.12+ and the zstandard package (pip install zstandard).
"""
import hashlib
import pathlib
import sys
import tarfile

import zstandard

ARCHIVE = "cossacks152-data.tar.zst"


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(parts_dir, dest_dir):
    parts_dir = pathlib.Path(parts_dir)
    expected = {}
    for line in (parts_dir / "SHA256SUMS").read_text().splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            expected[name.lstrip("*")] = digest

    parts = sorted(name for name in expected if name.startswith(ARCHIVE + ".part-"))
    if not parts or ARCHIVE not in expected:
        sys.exit("SHA256SUMS does not list the archive and its parts")
    for name in parts:
        if sha256(parts_dir / name) != expected[name]:
            sys.exit(f"checksum mismatch: {name}")

    archive = parts_dir / ARCHIVE
    with open(archive, "wb") as out:
        for name in parts:
            with open(parts_dir / name, "rb") as part:
                while chunk := part.read(1 << 20):
                    out.write(chunk)
    if sha256(archive) != expected[ARCHIVE]:
        sys.exit(f"checksum mismatch: {ARCHIVE}")

    dest_dir = pathlib.Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    with open(archive, "rb") as f, zstandard.ZstdDecompressor().stream_reader(f) as stream:
        with tarfile.open(fileobj=stream, mode="r|") as tar:
            for member in tar:
                if member.name != "data" and not member.name.startswith("data/"):
                    sys.exit(f"unexpected path in archive: {member.name}")
                tar.extract(member, dest_dir, filter="data")
                count += member.isfile()
    archive.unlink()
    print(f"Verified {len(parts)} parts and extracted {count} files to {dest_dir / 'data'}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
