# Artifacts

Generators for the CTF's concrete content. Every secret and flag is derived from
a single **per-build seed** (`derive.py`), so each build produces a fresh, fully
reproducible range. The seed lives only in `chain.yml` (gitignored) and is never
placed on a VM.

```
make -C artifacts seed     # write a fresh seed into artifacts/chain.yml
make artifacts             # generate everything into artifacts/out/
```

| Output | Stage | Generator | Found on the box at |
|--------|-------|-----------|---------------------|
| `out/sync.pcap` | 4 | `pcap/make_pcap.py` — svc-sync creds in cleartext FTP, buried in ARP/DNS/HTTP noise (F8) | dmz `/var/backups/ops/` |
| `out/polyglot.gif` | 3 | `polyglot/make_polyglot.py` — valid GIF with a hidden ZIP (seed-derived handover note) | dmz uploads/media |
| `out/meridian-infra/` | 6 | `git/make_repo.py` — git repo with eng-team history, the ops-deploy credential committed then removed, and `config/ops.enc` (weak-KDF AES-CTR) | internal `/opt/src/` + Gitea |
| `out/secrets.bin` + `unlock.py` | 7 | `vault/make_vault.py` — AES-CTR, short seed-derived PIN, no nonce reuse (F9) | internal `/opt/vault/` (0700 ops-deploy) |
| `out/user.txt`, `out/root.txt` | 5, 8 | `make_flags.py` | internal homes / `/root` |
| `out/secrets.generated.yml` | — | `make_flags.py` | **build host only** — the roles read it to seed accounts, the portal, and the bot |

Each artifact is **placed on a VM and discovered through the chain** — none is
offered as a download. The intended recovery path for each is scripted in
[`solutions/solvers/`](../solutions/solvers/).

The XOR generator (`xor/`) and its solver are retained but unused as of DESIGN
v1.1 (Stage 6 moved to the git host).

Dependencies are pinned in `requirements.txt`. `derive.py` is standard-library
plus PyYAML.
