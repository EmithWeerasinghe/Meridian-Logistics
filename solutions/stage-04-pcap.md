# Stage 4: Credential recovery from a packet capture

With a shell on the DMZ, the attacker looks where operations leave artifacts. A
nightly sync job left a packet capture under `/var/backups/ops`, and the capture
holds an internal file sync that authenticated in cleartext FTP. Following the
stream reveals the `svc-sync` account and password.

- **Goal:** recover the `svc-sync` credentials.
- **Hand-off:** `svc-sync` is reused for SSH on `meridian-internal`, the Stage 5
  pivot.
- **Control:** F8, the capture contains only the `svc-sync` authentication, no
  other credential and nothing about the vault; F3, no plaintext copy of the
  credential and no SSH key into internal exists anywhere on the DMZ.
- **Detection:** rule 100132, auditd records the `portal` user reading
  `/var/backups/ops` (dedicated key `meridian_backup`).

## Intended exploit

Locate and read the capture from the Stage 3 shell:

```bash
ls -la /var/backups/ops          # sync-<date>.pcap
```

Follow the FTP control stream (Wireshark, `tshark`, or the intended solver
[`solvers/solve_pcap.py`](solvers/solve_pcap.py)) and read the cleartext
`USER`/`PASS`:

```bash
python solvers/solve_pcap.py /var/backups/ops/sync-*.pcap
# svc-sync credentials: svc-sync:<password>
```

The capture is buried in realistic ARP/DNS/HTTP background traffic, so the FTP
control channel (port 21) has to be picked out: the solver filters on it.

## Why the other routes are dead ends

| Attempt | Result |
|---------|--------|
| Grep the DMZ filesystem for the credential | it is not stored in cleartext anywhere on the host, only on the wire inside the capture (F3) |
| Find an SSH key to internal on the DMZ | none exists; the build asserts there are no private keys under `/home`, `/root`, `/opt/portal` (F3) |
| Expect more loot in the capture | the capture holds only the `svc-sync` auth (F8) |

## Mitigation (for the write-up)

Move service-to-service sync to an encrypted transport (SFTP/FTPS), stop
retaining captures that embed credentials, and do not reuse a sync account for
interactive login.
