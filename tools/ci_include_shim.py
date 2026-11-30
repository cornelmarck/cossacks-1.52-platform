#!/usr/bin/env python3
"""Make the Windows-written sources build on a case-sensitive file system (Linux CI).

The sources spell many #include names with different capitalisation than the files on disk
(e.g. "ResFile.h" for MainExe/Resfile.h, "arc/gscarch.h" for MainExe/Arc/GSCarch.h). Windows
and macOS ignore case; Linux does not, so nearly every translation unit fails there.

This script reproduces case-insensitive lookup for exactly the spellings the sources use:

1. For every file or folder name that appears in an #include path, it adds a symlink with that
   spelling next to each differently-capitalised match in src/, pointing at the real entry
   (src/MainExe/ResFile.h -> Resfile.h). Links live next to the real files, so a header found
   through a link resolves its own quoted includes from its real folder, and two folders that
   each contain e.g. Bmptool.h each keep resolving to their own copy.
2. System headers spelled with a capital letter (Math.h) get a forwarding header in
   build/inc_ci, which build/flags.sh adds as a last-resort include folder when it exists.

Run it before building:   python3 tools/ci_include_shim.py
Remove what it created:   python3 tools/ci_include_shim.py --clean

Based on the build/inc_ci shim from rayan54fr/cossacks-1.52-platform-test (260de74).
"""
import os
import re
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "src")
FALLBACK = os.path.join(ROOT, "build", "inc_ci")
LINK_LIST = os.path.join(FALLBACK, "links.txt")
SRC_EXT = (".c", ".cpp", ".cc", ".h", ".hpp", ".hh", ".inc", ".inl")
SYSTEM_ALIASES = {"Math.h": "math.h", "String.h": "string.h", "Stdio.h": "stdio.h",
                  "Stdlib.h": "stdlib.h", "Time.h": "time.h", "Ctype.h": "ctype.h"}
INCLUDE = re.compile(r'^\s*#\s*include\s*["<]([^">]+)[">]', re.M)


def clean():
    if os.path.exists(LINK_LIST):
        with open(LINK_LIST) as f:
            for path in f.read().split("\n"):
                if path and os.path.islink(path):
                    os.unlink(path)
    if os.path.isdir(FALLBACK):
        shutil.rmtree(FALLBACK)


def main():
    clean()
    if "--clean" in sys.argv:
        print("ci_include_shim: removed generated links")
        return

    # Every path component used in an #include (file and folder names), as spelled.
    spellings = set()
    for dirpath, _dirs, files in os.walk(SRC):
        for name in files:
            if name.lower().endswith(SRC_EXT):
                with open(os.path.join(dirpath, name), encoding="latin-1") as f:
                    for match in INCLUDE.finditer(f.read()):
                        parts = match.group(1).strip().replace("\\", "/").split("/")
                        spellings.update(p for p in parts if p not in ("", ".", ".."))
    by_lower = {}
    for spelling in spellings:
        by_lower.setdefault(spelling.lower(), set()).add(spelling)

    # 1. Sibling links wherever a differently-capitalised entry exists.
    created = []
    ambiguous = []
    for dirpath, dirs, files in os.walk(SRC):
        entries = dirs + files
        lower_to_real = {}
        for entry in entries:
            lower_to_real.setdefault(entry.lower(), []).append(entry)
        for lower, reals in lower_to_real.items():
            for spelling in by_lower.get(lower, ()):
                if spelling in entries:
                    continue  # the exact spelling already exists here
                if len(reals) > 1:
                    ambiguous.append(os.path.join(dirpath, spelling))
                    continue
                link = os.path.join(dirpath, spelling)
                try:
                    os.symlink(reals[0], link)  # relative: same folder
                except FileExistsError:
                    continue  # case-insensitive file system: the spelling already resolves
                created.append(link)

    # 2. Forwarding headers for capitalised system headers.
    os.makedirs(FALLBACK)
    forwarded = 0
    for spelling, target in SYSTEM_ALIASES.items():
        if spelling in spellings:
            with open(os.path.join(FALLBACK, spelling), "w") as f:
                f.write("#include <%s>\n" % target)
            forwarded += 1

    with open(LINK_LIST, "w") as f:
        f.write("\n".join(created) + "\n")
    print("ci_include_shim: %d include name spellings, %d links created, %d system headers "
          "forwarded" % (len(spellings), len(created), forwarded))
    for path in ambiguous:
        print("ci_include_shim: skipped ambiguous %s" % os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main()
