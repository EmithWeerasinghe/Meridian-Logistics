# Stage 4 — PCAP credential recovery

**Stub.** Full walkthrough added in the build phase.

- **Goal:** recover the svc-sync credentials.
- **Path:** read `/var/backups/ops/sync-*.pcap`, follow the FTP stream, extract
  the cleartext `USER`/`PASS`.
- **Hand-off:** svc-sync creds → pivot to meridian-internal (Stage 5).
- **Control:** F8 (PCAP holds only this auth), F3 (no plaintext copy on dmz).
- **Detection:** historical cleartext-auth flow; `portal` reading `/var/backups`.
