# Intended solvers

One script per planted artifact, each recovering the secret the way the player
is meant to — from the artifact alone, with no access to the build seed. They
double as regression checks: `tests/` can run them against freshly generated
artifacts to confirm the chain is solvable.

| Solver | Artifact | Technique |
|--------|----------|-----------|
| `solve_pcap.py` | `sync.pcap` | Follow the FTP stream; read cleartext `USER`/`PASS` |
| `solve_polyglot.py` | `polyglot.gif` | Open the image as a ZIP; extract the hidden archive |
| `solve_git_history.py` | `meridian-infra` repo | Recover the committed-then-removed credential from `git log`; or brute the weak-KDF `config/ops.enc` |
| `solve_aesctr.py` | `secrets.bin` (+ `unlock.py`) | Brute the short PIN; reproduce the KDF; decrypt |

`solve_xor.py` is retained but unused as of DESIGN v1.1 (the XOR blob was retired
when Stage 6 moved to the git host).

```
pip install -r requirements.txt    # pinned
python solve_pcap.py    ../../artifacts/out/sync.pcap
python solve_polyglot.py ../../artifacts/out/polyglot.gif
python solve_xor.py     ../../artifacts/out/creds.enc
python solve_aesctr.py  ../../artifacts/out/secrets.bin
```
