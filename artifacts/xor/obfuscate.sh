#!/usr/bin/env bash
# Repeating-key XOR "obfuscation" used for the internal backup blob.
# The key is supplied via the XORKEY environment variable and is deliberately
# NOT stored in this script (control F10): this file reveals the algorithm only.
#
# Usage: XORKEY=<key> ./obfuscate.sh <infile> <outfile>
set -euo pipefail
: "${XORKEY:?set XORKEY to the repeating key}"

python3 - "$1" "$2" <<'PY'
import os, sys
key = os.environ["XORKEY"].encode()
data = open(sys.argv[1], "rb").read()
out = bytes(b ^ key[i % len(key)] for i, b in enumerate(data))
open(sys.argv[2], "wb").write(out)
PY
