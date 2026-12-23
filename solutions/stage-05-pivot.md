# Stage 5: Pivot to meridian-internal (user flag)

The recovered `svc-sync` credentials are not useful on the DMZ, but the same
account is reused for SSH on `meridian-internal`, which accepts connections only
from the perimeter host. Pivoting through the DMZ foothold lands an unprivileged
shell on internal, where the user flag sits in the account's home directory.

- **Goal:** an unprivileged shell on `meridian-internal`; capture the user flag.
- **Hand-off:** `~svc-sync/user.txt`, and read access to the `meridian-infra`
  checkout under `/opt/src` that Stage 6 uses.
- **Control:** F4, `svc-sync` cannot read the `/opt/vault` store (0700,
  `ops-deploy`), so Stage 7 cannot be skipped; the only way forward is Stage 6.
- **Detection:** rule 100141 (the SSH login as `svc-sync` from `10.10.10.10`)
  and rule 100142 / Suricata 1000005 (the same east-west connection seen on the
  segment).

## Intended exploit

From the DMZ foothold, reuse the credentials to SSH east-west into internal:

```bash
ssh svc-sync@10.10.10.20
cat ~/user.txt            # user flag
```

The internal host's firewall is pivot-only: it accepts SSH only from the DMZ
(`10.10.10.10`), so the connection has to originate from the foothold, not from
the operator workstation.

## Why the other routes are dead ends

| Attempt | Result |
|---------|--------|
| SSH to internal directly from the operator workstation | blocked, the segment firewall only allows internal's SSH from the DMZ |
| Reuse `svc-sync` to read the vault and skip to svc-admin | denied, `/opt/vault` is 0700 `ops-deploy`; `svc-sync` cannot read it (F4) |
| Another account reads `~svc-sync/user.txt` | the flag file is group-readable only within the account; other chain accounts are denied |

## Mitigation (for the write-up)

Do not reuse a perimeter sync account for interactive internal login; separate
and rotate the credentials, and segment management SSH so a DMZ host is not a
trusted jump point into internal.
