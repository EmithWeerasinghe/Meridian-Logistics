# Stage 5 — Pivot to meridian-internal

**Stub.** Full walkthrough added in the build phase.

- **Goal:** land an unprivileged shell on meridian-internal; capture the user flag.
- **Path:** SSH east-west from dmz to internal reusing the svc-sync credentials.
- **Hand-off:** `~svc-sync/user.txt`; reach `/opt/backup/creds.enc` (Stage 6).
- **Control:** F4 — svc-sync cannot read `/opt/vault`, so Stage 6 is required.
- **Detection:** east-west SSH dmz→internal; first-time source for the account.
