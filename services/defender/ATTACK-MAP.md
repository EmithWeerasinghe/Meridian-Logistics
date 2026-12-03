# ATT&CK mapping — Meridian detections

Each stage, the rule(s) that fire, the log source, the MITRE ATT&CK technique(s),
and whether the detection was **verified firing against the live range** on
2026-12-03 (see `docs/evidence/detections.md` for the per-stage timestamps).

| Stage | Rule(s) | Log source | ATT&CK technique | Live-verified |
|-------|---------|------------|------------------|---------------|
| 1 — SQLi login bypass | 100101 | portal app log | **T1190** Exploit Public-Facing Application | ✅ |
| 2 — Stored XSS delivery | 100111 | portal app log | **T1059.007** JavaScript | ✅ |
| 2 — Cookie replay (admin session) | 100112 | portal app log | **T1539** Steal Web Session Cookie; **T1550.004** Web Session Cookie | ✅ |
| 2 — Admin-bot egress | 100113 / Suricata 1000002 | Suricata eve | **T1048** Exfiltration Over Alternative Protocol | replay-only¹ |
| 3 — Polyglot → SSTI → shell | 100121 | auditd (`meridian_shell`) | **T1190**; **T1059.004** Unix Shell | ✅ |
| 4 — Cleartext FTP creds | 100131 / Suricata 1000004 | Suricata eve | **T1040** Network Sniffing | replay-only² |
| 4 — Backup read by web user | 100132 | auditd (`meridian_backup`) | **T1552.001** Credentials In Files | ✅ |
| 5 — Lateral SSH (pivot) | 100141 | sshd | **T1021.004** SSH; **T1078** Valid Accounts | ✅ |
| 5 — East-west SSH (network) | 100142 / Suricata 1000005 | Suricata eve | **T1021.004** SSH | ✅ |
| 6 — Repo / git-history access | 100151 | auditd (`meridian_repo`) | **T1552.001** Credentials In Files | ✅ |
| 6 — Account pivot → ops-deploy | 100152 | sshd | **T1078** Valid Accounts | ✅ |
| 7 — Vault unlock | 100161 | auditd (`meridian_vault`) | **T1555** Credentials from Password Stores | ✅ |
| 7 — Account pivot → svc-admin | 100162 | sshd | **T1078** Valid Accounts | ✅ |
| 8 — Sudo helper invoked | 100171 | sudo | **T1548.003** Sudo and Sudo Caching | ✅ |
| 8 — Root exec from writable path (script) | 100173 | auditd (`meridian_rootexec`) | **T1548.003**; **T1574.007** Path Interception by PATH Env Var | ✅ |
| 8 — Root exec from writable path (binary) | 100172 | auditd (`meridian_rootexec`) | **T1548.003**; **T1574.007** | rule present³ |

Every stage has at least one **live-verified** host-based detection, and the
false-positive run (10 min of benign traffic) raised **0** alerts
(`docs/evidence/detections.md`).

**Notes**
1. The stolen-cookie beacon is reverse-tunnelled over the DMZ loopback, so it
   never crosses `eth1`; the signature fires only when the recorded capture is
   replayed (`make replay`). The host-based replay detection (100112) covers the
   same intent and fires live.
2. The svc-sync credential is recovered from a **static** packet capture, not a
   live FTP session, so no cleartext FTP traverses the segment live; signature
   fires on replay only. The host-based backup-read detection (100132) fires live.
3. The chain's PATH-hijack uses a **shell-script** fake `tar` (→ 100173). 100172
   is the equivalent rule for a **compiled** fake binary (`exe` in a user-writable
   path); kept for coverage, not exercised by the scripted solve.

Suricata on the defender sees east-west **unicast** on the isolated segment
(100142 fired live on the Stage-5 SSH), so the IDS pipeline is working; the two
replay-only signatures simply have no live traffic to match in this chain.
