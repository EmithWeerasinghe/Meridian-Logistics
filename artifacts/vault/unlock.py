#!/usr/bin/env python3
"""Vault unlock wrapper placed beside secrets.bin on meridian-internal.

It exposes the weak key derivation (salt + short PIN): this is what tells the
player the intended solve is to brute-force the PIN (DESIGN Stage 7 / F9).

Usage: unlock.py <pin> <secrets.bin>
"""
import sys
from hashlib import sha256

from Crypto.Cipher import AES

SALT = "meridian-vault"


def derive_key(pin: str) -> bytes:
    return sha256((SALT + pin).encode()).digest()[:16]


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("usage: unlock.py <pin> <secrets.bin>")
    pin, path = sys.argv[1], sys.argv[2]
    blob = open(path, "rb").read()
    nonce, ciphertext = blob[:8], blob[8:]
    cipher = AES.new(derive_key(pin), AES.MODE_CTR, nonce=nonce)
    sys.stdout.buffer.write(cipher.decrypt(ciphertext))


if __name__ == "__main__":
    main()
