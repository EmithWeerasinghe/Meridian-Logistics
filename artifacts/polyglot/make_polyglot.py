#!/usr/bin/env python3
"""Stage 3 artifact: a GIF/ZIP polyglot — a byte-valid GIF89a image that also
contains a hidden ZIP archive appended after the image trailer. The image opens
normally and passes a magic-byte check; a ZIP reader finds the archive.

The archive holds a seed-derived handover note planted on the DMZ. It is a
realistic breadcrumb (it points at the ops packet-capture backup) and carries no
credential, so it creates no shortcut.
"""
import argparse
import io
import os
import struct
import sys
import zipfile

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if os.path.exists(os.path.join(_p, "derive.py")) and _p not in sys.path:
        sys.path.insert(0, _p)
from derive import load  # noqa: E402


def _gif() -> bytes:
    out = bytearray()
    out += b"GIF89a"
    out += struct.pack("<HH", 1, 1)       # 1x1 logical screen
    out += bytes([0x00, 0x00, 0x00])      # packed, bg colour, aspect
    out += b"\x2C" + struct.pack("<HHHH", 0, 0, 1, 1) + b"\x00"  # image descriptor
    out += b"\x02\x02\x44\x01\x00"        # minimal image data
    out += b"\x3B"                        # trailer
    return bytes(out)


def build(note: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("handover.txt", note)
    return _gif() + buf.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    s = load(args.config)
    note = (
        "Internal ops handover\n"
        "---------------------\n"
        "The nightly sync to meridian-internal still runs over plain FTP. The\n"
        "capture is archived under /var/backups/ops on this host. Rotate the\n"
        "svc-sync credential and move the sync to SFTP before launch.\n"
        f"ref: {s.polyglot_ref}\n"
    )
    with open(args.out, "wb") as fh:
        fh.write(build(note))


if __name__ == "__main__":
    main()
