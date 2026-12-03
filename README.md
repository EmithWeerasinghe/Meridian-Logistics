# Meridian Logistics — Purple-Team CTF Range

A single-player, medium-difficulty **purple-team** cyber range for a fictional
freight company. You work an intrusion from the public perimeter all the way to
root on the internal host across **eight stages / three flags**, then switch
seats and confirm the very same activity from the defender's side — reading the
telemetry, verifying what fired, and validating or tuning the detections mapped
to every stage.

The range runs entirely on an **isolated, offline** VMware network. Every flag
and secret is derived per build from a random seed; nothing sensitive is stored
in this repository.

![Local assessment console at 0%](docs/img/dashboard-stages.png)

---

## Table of contents

- [Why this exists](#why-this-exists)
- [Architecture](#architecture)
- [The attack chain](#the-attack-chain)
- [Detection coverage](#detection-coverage)
- [Requirements](#requirements)
- [Deployment modes](#deployment-modes)
- [Installation](#installation)
- [How to play](#how-to-play)
- [Resetting cleanly](#resetting-cleanly)
- [Repository layout](#repository-layout)
- [Safety, legal & ethical use](#safety-legal--ethical-use)
- [License](#license)

---

## Why this exists

Most CTFs teach you to *break in*. Meridian is built to teach you to break in
**and** to see yourself doing it. Each offensive action is paired with the
signal it leaves behind, so the exercise trains both halves of the purple team:

- **Red** — a realistic, ordered kill chain: web exploitation, code execution,
  credential recovery, lateral movement, and privilege escalation.
- **Blue** — a working SIEM (Wazuh) and network IDS (Suricata) on a dedicated
  defender host. All 8 stages ship with pre-deployed Wazuh and Suricata
  detections that fire out of the box, paired with an offline dataset and replay
  mode for detection engineering and rule tuning.

**Learning objectives**

1. Chain eight distinct vulnerability classes into one coherent compromise.
2. Recover and reuse credentials across host and account boundaries.
3. Map each technique to **MITRE ATT&CK** and to a concrete log source.
4. Author and validate detections, and measure them against a false-positive
   baseline.

---

## Architecture

Three virtual machines sit on a single **host-only, no-internet** segment
(`10.10.10.0/24`). Your operator workstation reaches only the perimeter host;
everything deeper is reached by moving *through* the network.

```mermaid
flowchart LR
  op["Operator workstation<br/>10.10.10.1"]
  subgraph seg["Isolated segment — 10.10.10.0/24 (no internet)"]
    direction TB
    dmz["meridian-dmz<br/>10.10.10.10<br/>web portal (perimeter)"]
    int["meridian-internal<br/>10.10.10.20<br/>wiki, git, services"]
    def["meridian-defender<br/>10.10.10.30<br/>monitoring + network IDS"]
  end
  op ==>|"HTTP"| dmz
  dmz -->|"pivot"| int
  dmz -. "host + network logs" .-> def
  int -. "host logs" .-> def
```

| Host | Address | Role |
|------|---------|------|
| `meridian-dmz` | `10.10.10.10` | Internet-facing partner web portal (your only way in) |
| `meridian-internal` | `10.10.10.20` | Wiki, Git server, backend services, the credential vault |
| `meridian-defender` | `10.10.10.30` | Wazuh manager + indexer and Suricata IDS (blue-team) |

> A rendered copy of this diagram is in [`docs/img/architecture.png`](docs/img/architecture.png).

---

## The attack chain

Eight stages, worked in order; each hands you what the next one needs. Three
flags mark the milestones (★).

```mermaid
flowchart LR
  s1["1. Portal login<br/>(injection)"] --> s2["2. Stored note<br/>★ WEB"]
  s2 --> s3["3. File upload<br/>(code execution)"]
  s3 --> s4["4. Recover<br/>credentials"]
  s4 --> s5["5. Pivot inward<br/>★ USER"]
  s5 --> s6["6. Repository<br/>history"]
  s6 --> s7["7. Encrypted<br/>store"]
  s7 --> s8["8. Privilege<br/>escalation ★ ROOT"]
```

| # | Stage | Technique class | Flag |
|---|-------|-----------------|------|
| 1 | Portal login | SQL injection / auth bypass | |
| 2 | Shipment note | Stored XSS → admin session | ★ **web** |
| 3 | Admin upload | Polyglot → SSTI → RCE | |
| 4 | DMZ foothold | Credential recovery (PCAP) | |
| 5 | Pivot to internal | Lateral SSH | ★ **user** |
| 6 | Infra repository | Secret in Git history | |
| 7 | Credential vault | Encrypted store (AES-CTR) | |
| 8 | Privilege escalation | sudo `PATH` hijack | ★ **root** |

> A rendered copy of this diagram is in [`docs/img/attack-chain.png`](docs/img/attack-chain.png).

---

## Detection coverage

The defender runs **Wazuh 4.9** (single-node manager + indexer) and **Suricata**
on the isolated segment. The screenshot below is from a real end-to-end solve:
every stage produced at least one host-based detection, mapped to MITRE ATT&CK,
with **zero** false positives over a 10-minute benign-traffic baseline.

![Live detection coverage](docs/img/defender-detections.png)

All 8 stages (13 custom Wazuh and Suricata rules) ship pre-deployed and
live-verified on `meridian-defender`. See
[`services/defender/ATTACK-MAP.md`](services/defender/ATTACK-MAP.md) for the full
rule-to-technique mapping and [`docs/player/DEFENDER-GUIDE.md`](docs/player/DEFENDER-GUIDE.md)
for the blue-team walkthrough.

> **Note on the SIEM UI:** Lite mode runs Wazuh headless (manager + indexer, no
> web dashboard) to fit a 16 GB laptop. The screenshot above is a rendered
> summary of meridian-defender's alerts.json from a verified end-to-end run,
> while the local console's Detections tab provides the stage-by-stage detection
> mapping.

---

## Requirements

**Host hardware**

| Mode | RAM for VMs | Recommended host |
|------|-------------|------------------|
| Lite | ~9 GB (2 + 2 + 5) | 16 GB laptop, 4+ cores, ~40 GB free disk |
| Full | ~13 GB (2 + 3 + 8) | 32 GB workstation, 8+ cores |

**Software** (host). Exact pinned versions live in
[`versions.env`](versions.env); `make preflight` refuses to build until the
installed `packer` and `vagrant` match.

- **VMware Workstation** (Windows/Linux) or **VMware Fusion** (macOS)
- **HashiCorp Packer** + the VMware and Vagrant plugins
- **Vagrant** + the **VMware Utility** and the `vagrant-vmware-desktop` plugin
- `make`, `bash`, `git`, and Python 3.11+ (for the local dashboard and tests)

Ansible is **not** required on the host — each guest provisions itself in-guest
via `ansible_local`, pinned to the version in `versions.env`.

---

## Deployment modes

| Mode | Command | What you get |
|------|---------|--------------|
| **Lite** | `make start-lite` | All three VMs sized for a 16 GB laptop. The default. |
| **Full** | `make start-full` | All three VMs with more CPU/RAM headroom. |
| **defender-only** | `cd infra/vagrant && vagrant up meridian-defender` then `make replay` | Bring up only the defender and **replay the recorded attack** into the live SIEM — practice detection engineering without running the offense. |
| **offline** | `make offline` | No VMs at all: analyze the committed static log dataset (`services/defender/dataset/`) with the example queries in `services/defender/offline/queries.md`. |

---

## Installation

> These steps build the range from scratch. The one-time Packer base-box build
> is the slow part (image download + build); bringing the VMs up afterward is
> quick.

1. **Install the hypervisor** — VMware Workstation or Fusion.
2. **Install the build toolchain** — Packer and Vagrant (with the VMware
   Utility and plugin) at the versions pinned in [`versions.env`](versions.env).
3. **Clone the repository** and enter it:
   ```bash
   git clone <your-fork-url> meridian-logistics && cd meridian-logistics
   ```
4. **(Optional) Move large build output off your system drive** by exporting
   `MERIDIAN_BUILD_ROOT=/path/with/space` before building.
5. **Create a per-build seed** — a single random seed derives every flag and
   secret. It never leaves your build host and is never placed on a VM:
   ```bash
   python -c "import secrets; open('artifacts/chain.yml','w').write('seed: \"%s\"\n' % secrets.token_hex(16))"
   ```
   (`artifacts/chain.yml` is gitignored. See `artifacts/chain.example.yml` for
   the format.)
6. **Verify your toolchain**: `make preflight` (and optionally `make validate`).
7. **Build the base image**: `make build`.
8. **Bring the range up**: `make start-lite` (or `make start-full`). Artifacts
   are generated in-guest automatically during provisioning.
9. **Start the local console** and open <http://127.0.0.1:5000>:
   ```bash
   cd dashboard && pip install -r requirements.txt && python app.py
   ```
10. **Confirm the range is healthy** (optional): `make test`.

---

## How to play

1. **Start the range** (`make start-lite`) and the **local console**
   (`python dashboard/app.py` → <http://127.0.0.1:5000>). The console tracks
   your eight stages, serves graded hints, and validates flags locally.

   ![Partner portal — your only way in](docs/img/portal-home.png)

2. **Begin at the perimeter.** From your operator workstation you can reach only
   the partner portal at `http://10.10.10.10`. Everything else is earned by
   moving through the network.

   ![Partner portal sign-in](docs/img/portal-login.png)

3. **Work the stages in order.** Each stage briefs you in the console and hands
   you what the next one needs. Capture the three flags — **web**, **user**,
   **root** — and submit each on its stage.

4. **Rules of engagement**
   - Work the stages **in order**; the chain is linear by design.
   - Flags are validated **entirely on your machine** against this build's seed;
     nothing is ever sent off-host.
   - Stuck? Reveal hints **one level at a time**. Hint 1 is always a spoiler-free
     nudge.
   - Treat it as an engagement: when you capture a flag, check whether the action
     was visible to the defender, and note what you would detect.

5. **Switch to blue.** When the offensive path is done, work the same engagement
   as a defender using [`docs/player/DEFENDER-GUIDE.md`](docs/player/DEFENDER-GUIDE.md):
   review the telemetry, confirm what fired, and practice tuning or extending the ruleset.

**Spoiler-graded docs:** [`WALKTHROUGH.md`](docs/player/WALKTHROUGH.md) (full
solution), [`HINTS.md`](docs/player/HINTS.md) (three graded hints per stage),
[`DEFENDER-GUIDE.md`](docs/player/DEFENDER-GUIDE.md) (blue-team side).

---

## Resetting cleanly

**The range**

```bash
make reset        # vagrant destroy -f for all three VMs + clears local .vagrant state
```

If you build snapshots yourself, you can instead roll each VM back to a clean
`baseline-lite` snapshot in VMware rather than rebuilding.

**The dashboard**

Progress lives in the gitignored `dashboard/instance/progress.db`. To return a
player to 0%:

- In the console: **Reset progress** (bottom of the dashboard), or
- Delete the database and restart — it is recreated empty:
  ```bash
  rm -f dashboard/instance/progress.db && python dashboard/app.py
  ```

---

## Repository layout

| Path | Contents |
|------|----------|
| `infra/` | Packer base-box build, Vagrant lifecycle, Ansible provisioning |
| `services/` | Application source: DMZ portal, admin bot, wiki, git, and the defender (Wazuh/Suricata) content |
| `artifacts/` | Seed-derived generators (flags, PCAP, polyglot, vault, git repo) |
| `solutions/` | Author write-ups and intended solvers, one per stage |
| `dashboard/` | The local player/assessment console (Flask) |
| `docs/` | Design document, player guides, and images |
| `tests/` | End-to-end chain tests, anti-shortcut controls, and dashboard tests |

---

## Safety, legal & ethical use

This range exists for **learning and authorized practice only**.

- Everything here is **fictional** — the company, hosts, accounts, and data are
  invented for the exercise.
- The environment is **intentionally vulnerable**. Keep it on the isolated,
  offline network it ships with. **Never** place it on a shared or public
  network, and never expose its services beyond your own lab.
- The techniques practiced here are for **defending systems and for testing
  systems you own or are explicitly authorized to test**. Using them against any
  system without clear, prior authorization is unlawful and outside the purpose
  of this project.
- Do not reuse any credential, payload, or artifact from this range against real
  services. They belong to the lab.

By running the range you accept that it is provided for education, that you are
responsible for keeping it isolated, and that you will apply what you learn only
where you are authorized to do so.

---

## License

Released under the [MIT License](LICENSE).
