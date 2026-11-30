# Defender (meridian-defender)

The blue-team host. **SIEM: Wazuh**, single-node (manager + indexer + dashboard),
plus **Suricata** for network IDS.

## Why Wazuh (resolves D3)

Wazuh single-node runs within the Lite-mode defender budget of ~5 GB (DESIGN
§6.1); ELK's Elasticsearch heap alone would push the host toward 6–8 GB and risk
the 16 GB ceiling. Wazuh is selected for Lite mode. (ELK remains a documented
alternative for a larger host; it is not what this build provisions.)

## Log forwarding

Wazuh agents on **meridian-dmz** and **meridian-internal** ship their logs to the
manager here:

- dmz → nginx access log, portal app log (`/var/log/meridian/portal.log`),
  `auth.log`, auditd. (`wazuh/agent-dmz.conf`)
- internal → `auth.log`, auditd, Gitea log. (`wazuh/agent-internal.conf`)
- Suricata runs on the defender and watches the mirrored segment (D1), writing
  `eve.json`, which the manager correlates.

## Detection content

- `wazuh/local_rules.xml` + `wazuh/local_decoder.xml` — rules for all eight
  stages, tagged with MITRE ATT&CK. Four detections are deliberately left as the
  authoring objective.
- `suricata/local.rules` — network signatures for the visible stages.
- `ATTACK-MAP.md` — stage → rule → technique table and the coverage gaps.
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
