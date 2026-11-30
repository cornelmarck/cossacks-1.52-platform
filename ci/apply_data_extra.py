#!/usr/bin/env python3
"""Add this repository's extra game files (data-extra/) to an unpacked game data folder.

Usage: apply_data_extra.py <data-dir>       e.g. Prod/game/data or web/data

data-extra/<lang>/... mirrors the layout of <data-dir>/<lang>/. Each file is copied over and its
path is added to that language's manifest.txt and manifest_local.txt, which the web build uses
to find files (it cannot list folders). Running it again is harmless.

Text files (TEXT/*.TXT) need no other registration: the engine loads every TEXT/*.TXT file of
the current language into one table and looks strings up by key, so data-extra/<lang>/TEXT/
EXTRA.TXT can add new strings without changing the original game files. Its keys must not
already exist in the game data (the first definition found wins).
"""
import pathlib
import shutil
import sys

EXTRA = pathlib.Path(__file__).resolve().parent.parent / "data-extra"


def register(manifest, entry):
    if not manifest.exists():
        return False
    lines = manifest.read_text(encoding="latin-1").splitlines()
    if entry in lines:
        return False
    with open(manifest, "a", encoding="latin-1", newline="\n") as f:
        f.write(entry + "\n")
    return True


def main(data_dir):
    data_dir = pathlib.Path(data_dir)
    copied = registered = 0
    for lang_dir in sorted(p for p in EXTRA.iterdir() if p.is_dir()):
        target = data_dir / lang_dir.name
        if not target.is_dir():
            sys.exit(f"missing language folder: {target}")
        for src in sorted(p for p in lang_dir.rglob("*") if p.is_file()):
            rel = src.relative_to(lang_dir)
            entry = rel.as_posix().upper()  # manifests and runtime lookups are upper case
            dest = target / entry
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            copied += 1
            for name in ("manifest.txt", "manifest_local.txt"):
                registered += register(target / name, entry)
    print(f"apply_data_extra: copied {copied} files, added {registered} manifest entries in {data_dir}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
