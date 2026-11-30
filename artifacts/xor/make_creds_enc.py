#!/usr/bin/env python3
"""Stage 6 artifact: the repeating-key XOR backup blob (creds.enc).

Key and the ops-deploy password are derived from the per-build seed. The
plaintext opens with a fixed, predictable header so recovery is a clean
known-plaintext attack (control F10); the key is never written into
obfuscate.sh.
"""
import argparse
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if os.path.exists(os.path.join(_p, "derive.py")) and _p not in sys.path:
        sys.path.insert(0, _p)
from derive import load  # noqa: E402

HEADER = b"MERIDIAN-BACKUP-v1\n"


def xor(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    s = load(args.config)
    plaintext = HEADER + f"ops-deploy:{s.ops_deploy}\n".encode()
    with open(args.out, "wb") as fh:
        fh.write(xor(plaintext, s.xor_key.encode()))


if __name__ == "__main__":
    main()
