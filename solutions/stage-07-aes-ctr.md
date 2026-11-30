# Stage 7 — AES-CTR with weak key derivation

**Stub.** Full walkthrough added in the build phase.

- **Goal:** recover the svc-admin credentials from `secrets.bin`.
- **Path:** as ops-deploy, read `/opt/vault/unlock.py` to see the salt+PIN
  derivation; brute-force the short PIN; decrypt the vault.
- **Hand-off:** svc-admin creds → the sudo helper (Stage 8).
- **Control:** F9 — single intended solve is the PIN brute; no nonce reuse.
- **Detection:** unlock wrapper execution; switch to svc-admin.
