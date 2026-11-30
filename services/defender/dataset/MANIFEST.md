# Recorded attack dataset

One full attacker run across the range, as flat logs. Used by both the replay
mode (fed to the live SIEM) and the offline mode (analysed in place). Values are
illustrative — no real flags or passwords.

| File | Host / source | Stages covered |
|------|---------------|----------------|
| `portal.log` | dmz — Flask app log | 1, 2 |
| `nginx_access.log` | dmz — nginx | 1, 2 |
| `audit-dmz.log` | dmz — auditd | 3, 4 |
| `auth-internal.log` | internal — sshd/su/sudo | 5, 6, 7, 8 |
| `audit-internal.log` | internal — auditd | 6, 7, 8 |
| `suricata-eve.json` | defender — Suricata | 1, 2, 3, 4, 5 |

A matching packet capture for Suricata replay is produced by the artifact
generators (`artifacts/out/sync.pcap`, Stage 4); extend it with the HTTP/SSH
flows above when a fuller capture is needed.
