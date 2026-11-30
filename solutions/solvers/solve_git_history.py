#!/usr/bin/env python3
"""Stage 6 solver (git host): recover the ops-deploy credential from the
meridian-infra repository.

Two intended paths, both shown:
  1. History — the credential was committed then removed; `git log -p` on the
     deploy script surfaces the old hardcoded value.
  2. Encrypted config — config/ops.enc uses a weak KDF (salt + 4-digit PIN);
     brute-force the PIN and decrypt. (unseal.py in the repo shows the scheme.)
"""
import re
import subprocess
import sys
from hashlib import sha256

from Crypto.Cipher import AES

SALT = "meridian-infra"   # from deploy/unseal.py in the repo


def from_history(repo: str):
    out = subprocess.run(
        ["git", "-C", repo, "log", "-p", "--", "deploy/release.sh"],
        check=True, capture_output=True, text=True).stdout
    # The removed line was `+OPS_DEPLOY_PW="..."`.
    matches = re.findall(r'OPS_DEPLOY_PW="([^"]+)"', out)
    return matches[0] if matches else None


def from_config(repo: str):
    blob = open(f"{repo}/config/ops.enc", "rb").read()
    nonce, ct = blob[:8], blob[8:]
    for pin in range(10000):
        key = sha256((SALT + "%04d" % pin).encode()).digest()[:16]
        plain = AES.new(key, AES.MODE_CTR, nonce=nonce).decrypt(ct)
        if plain.startswith(b"ops-deploy:"):
            return "%04d" % pin, plain.decode(errors="replace").strip()
    return None, None


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else "../../artifacts/out/meridian-infra"
    pw = from_history(repo)
    print(f"from history : ops-deploy:{pw}" if pw else "from history : not found")
    pin, cred = from_config(repo)
    print(f"from config  : PIN {pin} -> {cred}" if cred else "from config  : not recovered")
