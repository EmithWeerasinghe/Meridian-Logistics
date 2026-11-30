# ATT&CK mapping — Meridian detections

Each stage, the rule that fires, its log source, and the MITRE ATT&CK
technique(s). "Coverage" marks whether the detection ships built or is left as
the blue-team authoring objective (DESIGN §9).

| Stage | Rule(s) | Log source | ATT&CK technique | Coverage |
|-------|---------|------------|------------------|----------|
| 1 — SQLi login bypass | 100101 / Suricata 1000001 | portal app log + HTTP | **T1190** Exploit Public-Facing Application | built |
| 2 — Stored XSS delivery | 100111 | portal app log | **T1059.007** JavaScript | built |
| 2 — Cookie replay (admin session) | 100112 | portal app log | **T1539** Steal Web Session Cookie; **T1550.004** Web Session Cookie | built |
| 2 — Admin-bot egress | 100113 / Suricata 1000002 | Suricata eve | **T1048** Exfiltration Over Alternative Protocol | *gap (author it)* |
| 3 — Polyglot → SSTI → shell | 100121 / Suricata 1000003 | auditd + Suricata | **T1190**; **T1059.004** Unix Shell | *gap (author it)* |
| 4 — Cleartext FTP creds | 100131 / Suricata 1000004 | Suricata eve | **T1040** Network Sniffing | built |
| 4 — Backup read by portal | 100132 | auditd | **T1552.001** Credentials In Files | built |
| 5 — Lateral SSH (pivot) | 100141 / Suricata 1000005 | sshd + Suricata | **T1021.004** SSH; **T1078** Valid Accounts | built |
| 6 — Repo / git-history access | 100151 | auditd | **T1552.001** Credentials In Files | *gap (author it)* |
| 6 — Pivot svc-sync→ops-deploy | 100152 | su | **T1078** Valid Accounts | built |
| 7 — Vault unlock | 100161 | auditd | **T1555** Credentials from Password Stores | *gap (author it)* |
| 7 — Pivot ops-deploy→svc-admin | 100162 | su | **T1078** Valid Accounts | built |
| 8 — sudo helper invoked | 100171 | sudo | **T1548.003** Sudo and Sudo Caching | built |
| 8 — Root exec from writable path | 100172 | auditd | **T1548.003**; **T1574.007** Path Interception by PATH Env Var | built |

The four gaps are deliberate: they are the detections the player authors and
verifies during the blue-team exercise. Every gap has the data to write it (the
rule stub is commented in `local_rules.xml` or the Suricata signature exists but
the Wazuh correlation is left to the player).
