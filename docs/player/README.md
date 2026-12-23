# Meridian Logistics: training range

Meridian Logistics is a single-player, medium-difficulty purple-team exercise.
We present a small corporate network for a fictional freight company and invite
you to work an intrusion from the perimeter to full compromise, then confirm the
same activity from the defender's side. The goal is not only to capture the
three flags but to connect each offensive action to the signal it leaves behind.

## What you will do

You begin outside the network with access only to a public web portal. From
there you work inward across eight stages, capturing three flags along the way:

- **web**: you take control of the partner portal.
- **user**: you land an unprivileged shell on the internal host.
- **root**: you fully compromise the internal host.

When you have finished the offensive path, we recommend working the same
engagement as a defender: review the telemetry, confirm what fired, and validate
or tune the detections that ship with the range.

## Architecture

Three virtual machines sit on a single isolated network. Your workstation
reaches only the perimeter host; everything else is reached by moving through
the network.

```mermaid
flowchart TB
  op["Operator workstation<br/>10.10.10.1"]
  subgraph seg["Isolated segment: 10.10.10.0/24 (no internet)"]
    dmz["meridian-dmz<br/>10.10.10.10<br/>web portal (perimeter)"]
    int["meridian-internal<br/>10.10.10.20<br/>wiki, git, services"]
    def["meridian-defender<br/>10.10.10.30<br/>monitoring + network IDS"]
  end
  op -->|"HTTP"| dmz
  dmz -->|"pivot"| int
  dmz -. "host + network logs" .-> def
  int -. "host logs" .-> def
```

## Attack chain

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

## Setup

The range is built and run from the repository. In short:

1. Install a supported virtualization platform and the pinned build toolchain
   listed in the repository's version file.
2. Build the base image and generate the range content: `make build` then
   `make artifacts`.
3. Bring the range up on a 16 GB laptop: `make start-lite` (use `make start-full`
   for a larger host).
4. Track your progress with the local dashboard: from `dashboard/`, start it and
   open `http://127.0.0.1:5000`. It shows the stages, serves graded hints, and
   validates flags locally.
5. When you are done, tear everything down with `make reset`.

The full build prerequisites and commands are in the repository's top-level
documentation.

## Rules

- Work the stages in order; each one hands you what the next one needs.
- Submit each flag on its stage in the dashboard. Flags are validated on your
  own machine against this build; they are never sent anywhere.
- If you get stuck, reveal hints one level at a time (see the hints guide). The
  first level is a nudge and never gives the answer away.
- Treat it as an engagement: when you capture a flag, check whether the action
  that earned it was visible to the defender, and note what you would detect.

## Legal and ethical use

This range exists for learning and authorized practice only.

- Everything here is **fictional**. The company, hosts, accounts, and data are
  invented for the exercise.
- The environment is intentionally vulnerable. Keep it on the isolated,
  offline network it ships with. Never place it on a shared or public network,
  and never expose its services beyond your own lab.
- The techniques you practice here are for **defending systems and for testing
  systems you own or are explicitly authorized to test**. Using them against any
  system without clear, prior authorization is unlawful and outside the purpose
  of this exercise.
- Do not reuse any credential, payload, or artifact from this range against real
  services. They belong to the lab.

By running the range you accept that it is provided for education, that you are
responsible for keeping it isolated, and that you will apply what you learn only
where you are authorized to do so.

## Where to go next

- **[WALKTHROUGH.md](WALKTHROUGH.md)**: the full solution, end to end (spoilers).
- **[HINTS.md](HINTS.md)**: three graded hints per stage; open only what you need.
- **[DEFENDER-GUIDE.md](DEFENDER-GUIDE.md)**: the blue-team side: telemetry,
  detections, dashboards, and validating the detections that ship.
