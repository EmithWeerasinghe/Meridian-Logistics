#!/usr/bin/env python3
"""Stage 7 artifact: the AES-CTR vault (secrets.bin).

The key derives from a public salt and a short, seed-derived PIN with no real
KDF, so the single intended solve is to brute-force the PIN (control F9). The
CTR nonce is fresh and used once — no keystream-reuse shortcut.
"""
import argparse
import os
import sys
from hashlib import sha256

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if os.path.exists(os.path.join(_p, "derive.py")) and _p not in sys.path:
        sys.path.insert(0, _p)
from derive import load  # noqa: E402


def derive_key(salt: str, pin: str) -> bytes:
    return sha256((salt + pin).encode()).digest()[:16]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    s = load(args.config)
    key = derive_key(s.vault_salt, s.vault_pin)
    plaintext = f"svc-admin:{s.svc_admin}\n".encode()
    nonce = get_random_bytes(8)
    cipher = AES.new(key, AES.MODE_CTR, nonce=nonce)
    with open(args.out, "wb") as fh:
        fh.write(nonce + cipher.encrypt(plaintext))


if __name__ == "__main__":
    main()
