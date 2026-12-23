#!/usr/bin/env python3
"""Stage 7 solver: recover the svc-admin credentials from secrets.bin.

The key derives from a public salt and a short PIN (visible in unlock.py), so the
intended path is to brute-force the 4-digit PIN and decrypt.
"""
import sys
from hashlib import sha256

from Crypto.Cipher import AES

SALT = "meridian-vault"   # from unlock.py


def solve(path: str):
    blob = open(path, "rb").read()
    nonce, ciphertext = blob[:8], blob[8:]
    for pin in range(10000):
        key = sha256((SALT + "%04d" % pin).encode()).digest()[:16]
        plain = AES.new(key, AES.MODE_CTR, nonce=nonce).decrypt(ciphertext)
        if plain.startswith(b"svc-admin:"):
            return "%04d" % pin, plain.decode(errors="replace").strip()
    return None, None


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "../../artifacts/out/secrets.bin"
    pin, plain = solve(path)
    if pin is None:
        sys.exit("brute force failed")
    print(f"PIN {pin} -> {plain}")
