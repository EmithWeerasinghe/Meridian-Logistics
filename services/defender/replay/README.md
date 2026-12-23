# Defender-only mode (replay)

Replays the recorded attack (`../dataset/`) into the live SIEM so the analyst can
practise detection and triage without running the intrusion.

On meridian-defender:

```
sudo /opt/meridian/replay/replay.sh
```

or from the repo root: `make replay` (drives it over `vagrant ssh`).

What it does:
- streams the host logs into `/var/log/meridian-replay/`, which the Wazuh
  manager tails (the `defender_manager` role adds the localfile), re-stamped to
  now so they appear in the live window;
- replays the packet capture through Suricata's monitor interface (set `IFACE`),
  or appends the recorded `eve.json` if `tcpreplay` or the capture is absent.

Then review the alerts (Wazuh CLI/API and `alerts.json`, or the Meridian SOC
dashboard if you imported it) and work the `../investigation-worksheet.md`.
Every stage's rule is deployed and should fire;
the two network signatures (Stages 2 and 4) fire on replay of the recorded capture.
