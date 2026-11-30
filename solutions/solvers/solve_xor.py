#!/usr/bin/env python3
"""Stage 6 solver: recover the ops-deploy credentials from creds.enc.

Known-plaintext attack: the blob starts with a fixed header, so XOR-ing the
ciphertext against it reveals the repeating key, whose smallest period is the
key. Decrypt with it.
"""
import sys

HEADER = b"MERIDIAN-BACKUP-v1\n"


def _smallest_period(stream: bytes) -> int:
    for period in range(1, len(stream) + 1):
        if all(stream[i] == stream[i % period] for i in range(len(stream))):
            return period
    return len(stream)


def solve(path: str) -> str:
    ct = open(path, "rb").read()
    keystream = bytes(c ^ h for c, h in zip(ct[:len(HEADER)], HEADER))
    period = _smallest_period(keystream)
    key = keystream[:period]
    plain = bytes(c ^ key[i % len(key)] for i, c in enumerate(ct))
    return plain.decode(errors="replace")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "../../artifacts/out/creds.enc"
    plain = solve(path)
    if not plain.startswith(HEADER.decode()):
        sys.exit("recovery failed (header mismatch)")
    for line in plain.splitlines():
        if line.startswith("ops-deploy:"):
            print(f"recovered: {line}")
