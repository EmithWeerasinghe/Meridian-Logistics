# Defender's guide

The other half of the exercise is to see the intrusion from the inside. The
defender host collects telemetry from both service hosts and from the network,
and our task here is to confirm what the attack left behind, decide what it
means, and validate the detections already deployed for every stage.

## What we collect

- **Host logs** from the perimeter and internal hosts — the web portal's access
  and application logs, authentication and privilege-change events, and process
  and file-access auditing.
- **Network events** from a sensor that watches the segment and records the
  flows and signatures of interest.

Both feeds arrive at the defender host, where they are decoded, correlated into
alerts, and surfaced on a dashboard.

## The eight stages as we see them

For each stage there is an expected signal, and every one raises a pre-deployed
alert on the defender. The exercise is to validate and tune them against the raw
telemetry, not to write them.

| Stage | What we look for | Technique (ATT&CK) | Ready? |
|-------|------------------|--------------------|--------|
| 1 — Portal injection | Injection markers in the login request; a sign-in with no valid credential | T1190 | built |
| 2 — Stored note | A script payload stored in a note; a supervisor session used from an unusual client | T1059.007, T1539, T1550.004 | built |
| 2 — Review beacon | The reviewer reaching out to a host it should never contact | T1048 | built |
| 3 — Upload to code | The web process starting a shell | T1190, T1059.004 | built |
| 4 — Cleartext sync | A plaintext authentication on the wire; the web account reading the backups | T1040, T1552.001 | built |
| 5 — Pivot | A remote login to the internal host from the perimeter | T1021.004, T1078 | built |
| 6 — Repository | The pivot account reading the infrastructure checkout; a switch to a new account | T1552.001, T1078 | built |
| 7 — Encrypted store | The unlock program running; a switch to the privileged account | T1555, T1078 | built |
| 8 — Privilege escalation | The maintenance helper invoked, then a root process running from a writable path | T1548.003, T1574.007 | built |

## How to work it

1. **Reproduce the intrusion.** You do not have to run the live attack to
   practise. The defender-only replay feeds a recorded engagement into the
   monitoring stack so every built detection fires; the offline dataset lets you
   study the same engagement as flat logs, with no services running at all. Both
   are described in the defender host's materials.
2. **Confirm each stage** against the raw telemetry using the
   investigation worksheet, which has a line per stage: the alert to find, what
   to verify, the technique, and space to record what you conclude.
3. **Reconstruct the timeline** from first contact to full compromise, with
   timestamps, so the whole chain reads as one story.
4. **Validate and tune.** Every detection above is already deployed and fires on
   the live defender. Confirm each against the raw telemetry, then exercise the
   ruleset — test tuning and evasion (what variation would slip past?), and
   extend coverage where you see room. Replay the engagement and watch them fire.

## Containment question

Once you can see the whole chain, decide which single control, added at the
earliest point, would have broken it — and whether we would still have detected
the attempt. That trade-off between prevention and visibility is the point of
working both sides.
