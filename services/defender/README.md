# Defender (meridian-defender)

The blue-team host. **SIEM: Wazuh**, single-node (manager + indexer; the
dashboard is omitted for the Lite budget — review uses the agents, the Wazuh
CLI/API and `alerts.json`), plus **Suricata** for network IDS.

## Why Wazuh (resolves D3)

Wazuh single-node runs within the Lite-mode defender budget of ~5 GB (DESIGN
§6.1); ELK's Elasticsearch heap alone would push the host toward 6–8 GB and risk
the 16 GB ceiling. Wazuh is selected for Lite mode. (ELK remains a documented
alternative for a larger host; it is not what this build provisions.)

## Log forwarding

Wazuh agents on **meridian-dmz** and **meridian-internal** ship their logs to the
manager here. Each agent **enrols into its host group** (`dmz` / `internal`, via
`<enrollment><groups>` in the `wazuh_agent` role) so the manager serves it the
matching shared `agent.conf` — without that the agent only ships the stock logs
(`auth.log`, syslog) and the auditd/portal detections stay dark.

- dmz → nginx access log, portal app log (`/var/log/meridian/portal.log`,
  emitted by the portal with `event=…` lines), `auth.log`, auditd.
  (`wazuh/agent-dmz.conf`)
- internal → `auth.log`, auditd, Gitea log. (`wazuh/agent-internal.conf`)
- auditd watches use **dedicated keys** (`meridian_shell/backup/repo/vault/rootexec`)
  so a rule can identify the stage from `audit.key` alone. (`audit/meridian.rules.j2`)
- Suricata runs on the defender on `eth1` and **sees east-west unicast** on the
  isolated segment (e.g. the Stage-5 dmz→internal SSH), writing `eve.json`, which
  the manager ingests (a `json` localfile) and correlates. HTTP and the cookie
  beacon ride host loopback/tunnels and are not on the wire, so those signatures
  are exercised via `make replay` (resolves D1 for east-west traffic).

## Detection content

- `wazuh/local_rules.xml` + `wazuh/local_decoder.xml` — rules for all eight
  stages, tagged with MITRE ATT&CK. Every stage has at least one host-based
  detection **verified firing against the live range** (13 rules on the last
  run); see `docs/evidence/detections.md`. Rules chain off the built-in base rule
  (`5715` sshd, `sudo`, `80700` auditd, `86601` Suricata) and match decoded
  fields — `<field name="full_log">` does not match in Wazuh 4.9 and is not used.
- `suricata/local.rules` — network signatures. Only east-west SSH (1000005) is on
  the wire live; the HTTP/egress/FTP signatures fire on `make replay`.
- `ATTACK-MAP.md` — stage → rule → technique table with live-verification status.
- `dashboards/` — the **Meridian SOC** dashboard (timeline + ATT&CK coverage).
- `investigation-worksheet.md` — the analyst worksheet.

## Running without the live range

Two modes drive the SIEM without executing the attack:

- **Defender-only (replay):** `make replay` replays the recorded attack — host
  logs are fed to the manager and the capture is replayed through Suricata — so
  every detection fires. See `replay/`.
- **Offline (dataset):** `offline/` holds a full recorded attack as flat logs
  plus `queries.md`, for analysis with `grep`/`jq` and no running services.

Both read the shared dataset in `dataset/`.
