#!/usr/bin/env python3
"""Stage 3 solver: extract the hidden archive from the GIF/ZIP polyglot.

The file is a valid image, but a ZIP reader finds the appended archive (Python's
zipfile tolerates the image prefix). Lists and prints the hidden contents.
"""
import sys
import zipfile


def solve(path: str) -> dict:
    out = {}
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            out[name] = zf.read(name).decode(errors="replace")
    return out


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "../../artifacts/out/polyglot.gif"
    if not zipfile.is_zipfile(path):
        sys.exit("no ZIP archive found in the image")
    for name, content in solve(path).items():
        print(f"=== {name} ===")
        print(content)
