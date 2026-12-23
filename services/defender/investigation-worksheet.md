# Investigation worksheet: Meridian Logistics

Work the incident from the defender host. For each stage: find the alert,
confirm it in the raw logs, note the ATT&CK technique, and decide the response.
All detections are deployed; validate each against the raw logs and tune where noted.

How to use: review the alerts (the Wazuh CLI/API and `alerts.json`, or the
Meridian SOC dashboard if you imported it, see `dashboards/`), then fill the
findings column as you confirm each stage. Rule IDs and techniques are in
`ATTACK-MAP.md`.

---

### Stage 1: Initial access (SQLi)
- **Alert:** rule 100101 / Suricata `MERIDIAN SQLi login bypass` (1000001)
- **Confirm:** portal log `event=auth outcome=bypass` with SQL metacharacters in `user=`.
- **ATT&CK:** T1190
- **Pivot:** which `src` IP? did the same IP later use an admin session?
- **Findings:** ______________________________________________

### Stage 2: Stored XSS + session theft
- **Alert:** 100111 (payload stored), 100112 (admin session from a non-browser client)
- **Confirm:** `event=note_create xss=1`; then `event=admin_access ua=python…`.
- **Replay-only:** admin-bot egress (100113 / Suricata 1000002), fires when the
  recorded capture is replayed (`make replay`); validate it against the eve
  `MERIDIAN adminbot egress` alert.
- **ATT&CK:** T1059.007, T1539, T1550.004, (T1048)
- **Findings:** ______________________________________________

### Stage 3: RCE on the DMZ (polyglot → SSTI)
- **Alert:** rule 100121, gunicorn/python3 spawning a shell (auditd `meridian_shell`).
- **Confirm:** auditd `key="meridian_shell"` with `comm="sh" ppid_comm="gunicorn"`.
- **ATT&CK:** T1190, T1059.004
- **Findings:** ______________________________________________

### Stage 4: Credential recovery (PCAP)
- **Alert:** 100131 (cleartext FTP), 100132 (portal read /var/backups)
- **ATT&CK:** T1040, T1552.001
- **Findings:** ______________________________________________

### Stage 5: Lateral movement (pivot)
- **Alert:** 100141 / Suricata 1000005, SSH from 10.10.10.10 as svc-sync.
- **ATT&CK:** T1021.004, T1078
- **Pivot:** first time this account logged in from the DMZ?
- **Findings:** ______________________________________________

### Stage 6: Git-history credential + account pivot
- **Alert:** 100151, svc-sync reading `/opt/src/meridian-infra` (auditd `meridian_repo`).
- **Alert:** 100152, SSH login as ops-deploy from the DMZ (10.10.10.10).
- **ATT&CK:** T1552.001, T1078
- **Findings:** ______________________________________________

### Stage 7: Password store + account pivot
- **Alert:** 100161, read of the `/opt/vault` password store (auditd `meridian_vault`).
- **Alert:** 100162, SSH login as svc-admin from the DMZ (10.10.10.10).
- **ATT&CK:** T1555, T1078
- **Findings:** ______________________________________________

### Stage 8: Privilege escalation (sudo / PATH hijack)
- **Alert:** 100171 (sudo helper invoked), 100173 (helper's `tar` is an attacker
  shell script run as root), 100172 (same hijack with a compiled binary)
- **ATT&CK:** T1548.003, T1574.007
- **Response:** which binary name was hijacked? what should the fix be
  (see `solutions/stage-08-path-hijack.md` mitigation diff)?
- **Findings:** ______________________________________________

---

**Summary / timeline:** reconstruct the full kill chain from first alert to root,
with timestamps. **Containment:** which single control, added earliest, would
have broken the chain?
