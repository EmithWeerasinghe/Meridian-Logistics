# Meridian Logistics: Design Document

This document is the single reference for the Meridian Logistics range: what it
is, how the network is laid out, the full attack chain, the controls that keep
each stage at its intended difficulty, and the detection coverage on the blue
side. Provisioning files, write-ups, and tests follow what is described here.

## 1. Overview

Meridian Logistics is a single-player, medium-difficulty purple-team
Capture-the-Flag exercise. It presents a small, self-contained corporate network
for a fictional logistics company, and the player works both sides of the
engagement:

- **Red:** enumerate, exploit, and move laterally across the environment to
  capture three flags.
- **Blue:** observe the resulting telemetry on a dedicated monitoring host,
  confirm that the activity was detected, and validate or tune the detections
  that ship with the range.

The exercise is designed to be completed by one person on a single laptop. It has
no scoring server, no team infrastructure, and no dependence on external network
services. Each flag is paired with an expected detection outcome, so after
capturing a flag the player can verify whether the activity that earned it was
visible to the defender host.

## 2. Goals and constraints

### 2.1 Goals

- Deliver a coherent, realistic attack path at medium difficulty.
- Exercise both offensive tradecraft and detection engineering in one package.
- Run on commodity hardware (Section 6).
- Be fully reproducible from version-controlled provisioning.

### 2.2 Constraints

| # | Constraint | Rule |
|---|------------|------|
| C1 | Licensing | Free / open-source components only. No trial licenses, no paid tiers, nothing that needs a commercial key to function. |
| C2 | VM count | Exactly three VMs. No separate database host, jump box, or attacker VM beyond the player's own workstation. |
| C3 | Players | Single-player only. No multiplayer, shared state, or scoring service. |
| C4 | Difficulty | Nothing harder than medium. No zero-day-style chaining, no esoteric steps, no steps that depend on guessing. |
| C5 | Hardware | Runs in Lite mode on a 16 GB laptop with roughly 150 GB free disk. |
| C6 | Hypervisor | VMware, on an isolated host-only network segment. |
| C7 | Tone | Player-facing and internal documentation uses a neutral, professional voice. |

## 3. Difficulty and scope

Target rating: medium. What keeps it there:

- The entry point is discoverable through standard enumeration; no credential
  guessing or brute force is needed to begin.
- Each step has a signposted, deterministic path, using well-documented
  techniques rather than novel research.
- Lateral movement relies on realistic artifacts (reused credentials, secrets
  left in configuration or version-control history) rather than kernel exploits.
- No step requires custom exploit development or binary reverse engineering
  beyond trivial inspection.

The eight-stage chain is held at medium by keeping each recovery stage
individually easy and by the anti-shortcut controls in Section 7.5.

## 4. Architecture

### 4.1 Hosts

Three virtual machines on a single isolated VMware network segment:

| VM | Role | Primary stack |
|----|------|---------------|
| meridian-dmz | Internet-facing perimeter host; initial foothold | Nginx reverse proxy to a Flask application |
| meridian-internal | Internal services; lateral-movement target | DokuWiki + Gitea + backend services |
| meridian-defender | Monitoring / detection host (blue side) | Wazuh (SIEM) + Suricata (network IDS) |

The player's own laptop acts as the operator workstation and connects to the
isolated segment.

### 4.2 Network topology

```
                 host-only / private VMware segment (isolated, no NAT)
   ┌───────────────────────────────────────────────────────────────────┐
   │                                                                     │
   │   [meridian-dmz]  ────────────  [meridian-internal]                 │
   │    Nginx + Flask                 Wiki + Git                         │
   │        │                              │                             │
   │        └──────────────┬───────────────┘                            │
   │                       │ (east-west unicast seen by the defender)    │
   │                 [meridian-defender]                                 │
   │                  Wazuh + Suricata                                   │
   │                                                                     │
   └───────────────────────────────────────────────────────────────────┘
                       │
             operator workstation (player's host)
```

- The segment is isolated: no NAT, no bridge to the physical LAN, no outbound
  internet from the VMs. This keeps the exercise self-contained and prevents
  accidental exposure.
- meridian-dmz is reachable from the operator workstation (the simulated
  external entry point).
- meridian-internal is not directly reachable from the operator workstation; it
  is reached only by pivoting through meridian-dmz. Its host firewall accepts
  segment traffic only from the DMZ.
- meridian-defender collects host telemetry from both service hosts and watches
  the segment with Suricata.

### 4.3 Addressing

| Host | Role | IP |
|------|------|------|
| meridian-dmz | perimeter | `10.10.10.10` |
| meridian-internal | internal | `10.10.10.20` |
| meridian-defender | monitoring | `10.10.10.30` |
| operator workstation | player | `10.10.10.1` |

Segment: `10.10.10.0/24`, private and isolated.

## 5. Virtual machine specifications

### 5.1 meridian-dmz (perimeter / foothold)

- **Role:** public-facing web host holding the initial vulnerabilities.
- **Stack:** Nginx terminates HTTP and reverse-proxies to a Flask application
  behind Gunicorn.
- **Guest OS:** Debian 12.
- **Purpose in the kill chain:** external enumeration, web exploitation, a
  foothold on the host, and discovery of the internal pivot credentials.

### 5.2 meridian-internal (internal services / lateral movement)

- **Role:** internal collaboration services, reachable only after pivoting from
  the DMZ.
- **Stack:** a DokuWiki instance and a Gitea server, carrying realistic
  artifacts: documentation that leaks internal structure, and a Git repository
  whose history exposes a credential enabling further access.
- **Guest OS:** Debian 12.
- **Purpose in the kill chain:** lateral movement, credential reuse, secrets
  recovery, and privilege escalation to the final flag.

### 5.3 meridian-defender (monitoring / blue side)

- **Role:** detection and monitoring host, where the player works the blue-team
  portion.
- **Stack:** Wazuh single-node (manager + indexer) plus Suricata for network
  intrusion detection. The Wazuh web dashboard is omitted in Lite mode to fit the
  memory budget; review uses the Wazuh CLI/API, `alerts.json`, and the offline
  and replay datasets.
- **Guest OS:** Debian 12.
- **Purpose in the exercise:** validate detections for each red-team action, and
  tune or extend them.

## 6. Resource budget (Lite mode)

Target host: 16 GB RAM, roughly 150 GB free disk. Lite mode is the default
profile. It trades retention and background processing for a footprint that fits
the target laptop while leaving headroom for the host OS and the operator's
tools.

| VM | Lite-mode RAM | Notes |
|----|---------------|-------|
| meridian-dmz | 2 GB | Nginx + Flask, plus the Stage 2 headless review bot. |
| meridian-internal | 2 GB | Wiki + Git. |
| meridian-defender | 5 GB | Dominant consumer; Wazuh single-node with the indexer heap capped at 1 GB. |

Disk is thin-provisioned and capped; retention on the defender is capped in Lite
mode to protect headroom. Full mode (`profiles/full.yml`) raises the allocations
for a larger host. Lite-mode principles: minimal headless guest installs, no
desktop environments, a single-node SIEM, and sparing use of snapshots.

## 7. Scenario and attack path

### 7.1 Narrative framing

Meridian Logistics operates a customer-facing web portal (meridian-dmz) and
internal collaboration services (meridian-internal). The player is positioned as
an operator assessing the perimeter and then working inward, while the security
team's monitoring stack (meridian-defender) records the engagement.

### 7.2 Attack chain overview (8 stages, 3 flags)

Each stage's output feeds the next; none is a standalone challenge. Stage 5 is
the connective pivot that joins the DMZ and internal halves. Stages 1-4 run on
meridian-dmz; Stages 5-8 run on meridian-internal.

| # | Stage | Host | Technique | Yields |
|---|-------|------|-----------|--------|
| 1 | SQLi login bypass | dmz | Auth-bypass SQL injection | Support-agent access |
| 2 | Stored XSS + admin bot | dmz | Stored XSS → cookie theft | Admin panel · **WEB FLAG** |
| 3 | Polyglot image upload | dmz | Magic-byte bypass → Jinja2 SSTI | Shell on dmz (portal user) |
| 4 | PCAP credential recovery | dmz | Cleartext-protocol capture analysis | Internal pivot credentials |
| 5 | Pivot to internal | dmz→internal | Credential reuse over SSH | User shell · **USER FLAG** |
| 6 | Git-history recovery | internal | Committed-then-removed credential / weak-KDF config | ops-deploy credential |
| 7 | AES-CTR weak key derivation | internal | Weak KDF | svc-admin credential |
| 8 | env/PATH hijack via sudo helper | internal | PATH hijack of a root sudo helper | Root · **ROOT FLAG** |

Per-stage design is in Section 7.3; every credential and secret is catalogued in
Section 7.4.

### 7.3 Stage-by-stage design

Each stage lists what the player finds, what it hands to the next stage, the
intended solution, the realistic mistake it teaches, and the blue-team detection
it triggers.

#### Stage 1: SQLi login bypass (meridian-dmz)

- **Player finds:** the customer shipment-tracking portal exposes a login form at
  `/login`. `robots.txt` and a page-source comment point to a leftover backup
  under `/static/legacy/` that shows the agent login query concatenates the
  submitted username and password directly into SQL, and names a test account
  (`agent01`).
- **Hands to next stage:** an authenticated session as the low-privilege support
  agent `agent01`, which exposes the shipment-notes feature used in Stage 2.
- **Intended solution:** submit an auth-bypass payload (for example
  `agent01' -- `) after identifying the quote and comment context. No password,
  no brute force.
- **Realistic mistake it teaches:** string-concatenated SQL in the auth path, no
  parameterized queries.
- **Blue-team detection:** the portal app log flags SQL metacharacters in the
  `/login` POST (`sqli=1`) and records `outcome=bypass`; a Suricata HTTP rule
  flags the same request.

#### Stage 2: Stored XSS with an admin bot (meridian-dmz)

- **Player finds:** agents file shipment notes that a supervisor reviews. A
  headless review bot on the DMZ opens new notes on a timer; the note body is
  stored and rendered without output encoding in the supervisor's review queue.
- **Hands to next stage:** the supervisor session, granting access to the
  operations dashboard, where the web flag is displayed, and to the Stage 3
  upload.
- **Intended solution:** file a note whose stored script reads the operations
  dashboard (or the session cookie, which is not `HttpOnly`) and beacons it to a
  listener on the operator workstation; read the web flag.
- **Realistic mistake it teaches:** no output encoding, a session cookie without
  `HttpOnly`, no CSP, and trusting an internal "staff reviews submitted content"
  workflow.
- **Blue-team detection:** the stored payload is logged (`xss=1`); the supervisor
  area reached by a non-browser client replaying the cookie is logged
  (`replay=1`); the bot's egress to a non-portal host is a Suricata signature on
  replay.

#### Stage 3: Polyglot image upload → SSTI (meridian-dmz)

- **Player finds:** the operations dashboard has a label-template upload that
  validates files by image magic bytes, and a preview that renders the uploaded
  file through Jinja2 (`render_template_string`).
- **Hands to next stage:** code execution as the `portal` service user on
  meridian-dmz, with filesystem access to the Stage 4 packet capture.
- **Intended solution:** craft a polyglot whose leading bytes form a valid
  `GIF89a` header and whose body contains a Jinja2 payload; upload it and trigger
  the preview to execute.
- **Realistic mistake it teaches:** file-type validation by magic bytes only, and
  rendering untrusted uploads as templates (SSTI).
- **Blue-team detection:** auditd records the web stack spawning a shell as the
  `portal` user (dedicated key `meridian_shell`).

#### Stage 4: PCAP credential recovery (meridian-dmz)

- **Player finds:** a nightly operations backup left a packet capture under
  `/var/backups/ops`. It holds a cleartext FTP session between the DMZ and
  internal for a sync service.
- **Hands to next stage:** cleartext credentials for the internal sync account
  (`svc-sync`), reused for SSH on meridian-internal.
- **Intended solution:** open the capture, follow the FTP stream, and read the
  cleartext `USER`/`PASS`.
- **Realistic mistake it teaches:** cleartext protocols for internal
  service-to-service auth, retaining captures that embed secrets, and credential
  reuse across services.
- **Blue-team detection:** auditd records the `portal` user reading
  `/var/backups/ops` (dedicated key `meridian_backup`); on replay, Suricata flags
  the original cleartext-auth flow.

#### Stage 5: Pivot to meridian-internal

- **Player finds:** from the DMZ shell, internal addressing and the `svc-sync`
  credentials recovered in Stage 4.
- **Hands to next stage:** an SSH session on meridian-internal as the
  low-privilege `svc-sync`. The user flag sits in that user's home directory.
- **Intended solution:** reuse the recovered credentials to SSH east-west from
  the DMZ into internal, landing unprivileged.
- **Realistic mistake it teaches:** flat credential reuse between a perimeter
  sync account and an interactive internal login, with no segmentation of
  management SSH.
- **Blue-team detection:** the east-west SSH login as `svc-sync` from the DMZ,
  seen both on internal's sshd (rule 100141) and on the segment by Suricata
  (rule 100142).

#### Stage 6: ops-deploy recovery via the git host (meridian-internal)

- **Player finds:** as `svc-sync`, a developer checkout of the internal
  `meridian-infra` repository (readable by the pivot user) and the same repo in
  Gitea. Its history shows a deploy credential an engineer hardcoded and a later
  commit removed; `config/ops.enc` holds the same secret under a weak key
  derivation (salt + short PIN, shown in `deploy/unseal.py`).
- **Hands to next stage:** the `ops-deploy` credentials, the only account able to
  read the Stage 7 vault.
- **Intended solution:** recover the credential from history
  (`git log -p -- deploy/release.sh`) or by brute-forcing the short PIN and
  decrypting `config/ops.enc`. Both yield the same credential.
- **Realistic mistake it teaches:** committing a secret and assuming `git rm`
  erases it (it stays in history), compounded by a home-rolled weak KDF on the
  encrypted config that replaced it.
- **Blue-team detection:** auditd records `svc-sync` reading the repo checkout
  (dedicated key `meridian_repo`); the account pivot is the SSH login as
  `ops-deploy` from the DMZ (rule 100152).

#### Stage 7: AES-CTR with weak key derivation (meridian-internal)

- **Player finds:** as `ops-deploy`, and only as `ops-deploy` since `/opt/vault`
  is mode 0700 owned by that account (F4), a small secret vault `secrets.bin`
  encrypted with AES-CTR, plus `unlock.py`, which exposes the weak key
  derivation: the key comes from a public salt and a short PIN with no real KDF.
- **Hands to next stage:** the decrypted password for `svc-admin`, which is
  permitted to run the Stage 8 sudo helper.
- **Intended solution:** read the derivation from `unlock.py` and brute-force the
  short PIN (the search space is tiny) to recover the key and decrypt the
  `svc-admin` credential. The CTR nonce is fresh and not reused; the PIN brute is
  the single intended path (F9).
- **Realistic mistake it teaches:** a weak, guessable key derivation shipped
  beside the data it protects.
- **Blue-team detection:** auditd records the read of `/opt/vault` (dedicated key
  `meridian_vault`); the account pivot is the SSH login as `svc-admin` from the
  DMZ (rule 100162).

#### Stage 8: env/PATH hijack via a sudo helper (meridian-internal) → root

- **Player finds:** as `svc-admin`, `sudo -l` shows permission to run a
  maintenance helper (`/usr/local/bin/meridian-maint`) as root. The helper
  invokes `tar`/`gzip` by bare name, and the sudoers drop-in disables `env_reset`
  for that command, so the caller's `PATH` is inherited.
- **Hands to next stage:** a root shell on meridian-internal. The root flag is in
  `/root/root.txt`. End of chain.
- **Intended solution:** place a malicious binary named like the one the helper
  calls early in `PATH`, then run the helper via sudo; the planted binary runs as
  root.
- **Realistic mistake it teaches:** a sudo helper calling binaries by relative
  path, with `env_reset`/`secure_path` relaxed, and granting sudo to a wrapper
  that trusts the caller's environment.
- **Blue-team detection:** the sudo invocation of the helper (rule 100171) and
  the root-context execution of a binary from a user-writable path or of a
  shell-script `tar` (auditd key `meridian_rootexec`, rules 100172/100173).

### 7.4 Credentials and secrets catalogue

Every credential, flag, and secret in the chain, where it lives, and what
protects it. Concrete values are assigned per build from the seed (Section 11)
and never committed.

| ID | Secret / credential | Lives on (host : path / medium) | Weakness | Revealed by | Consumed by |
|----|---------------------|---------------------------------|----------|-------------|-------------|
| S-01 | Portal DB app login | dmz : `/opt/portal/instance/config` | Plaintext in app config; local-DB-scoped, reused nowhere (F3) | Stage 3 (post-shell) | App runtime |
| S-02 | Portal user hashes | dmz : portal DB `users` table | Hashed, but S1 bypasses auth without cracking | - | - |
| S-03 | Support-agent session | dmz : app session / cookie | Granted by the SQLi bypass | Stage 1 | Stage 2 |
| S-04 | Admin session cookie | dmz : admin-bot browser → stolen | No `HttpOnly`/CSP; readable by XSS | Stage 2 | Stage 2→3 |
| S-05 | **Web flag** | dmz : operations dashboard | - | Stage 2 | - |
| S-06 | Portal OS user | dmz : OS | RCE via SSTI; no upload sandbox | Stage 3 | Stages 4-5 |
| S-07 | Ops packet capture | dmz : `/var/backups/ops/` | Retained capture; holds only the `svc-sync` auth (F8) | Stage 3 | Stage 4 |
| S-08 | Internal sync credential | on the wire in S-07; account on internal | Cleartext protocol; reused for SSH; no copy on the DMZ (F3) | Stage 4 | Stage 5 |
| S-09 | **User flag** | internal : `~svc-sync/user.txt` | - | Stage 5 | - |
| S-10 | Infra git repo | internal : `/opt/src` + Gitea (readable by `svc-sync`) | ops-deploy credential committed then removed, recoverable from history (F10) | Stage 5 | Stage 6 |
| S-11 | Encrypted ops config | `config/ops.enc` (+ `deploy/unseal.py`) in the repo | AES-CTR, weak KDF (salt + short PIN); same secret as S-10 (F10) | Stage 6 | Stage 6 |
| S-12 | Deploy credential | recovered from S-10 / S-11 | Exposed by git history and a weak KDF | Stage 6 | Stage 7 |
| S-13 | AES-CTR vault | internal : `/opt/vault/` (0700 `ops-deploy`) | AES-CTR, weak KDF (short PIN); no nonce reuse; permission-gated (F4, F9) | Stage 6→7 | Stage 7 |
| S-14 | Vault unlock wrapper | internal : `/opt/vault/` (0700 `ops-deploy`) | Exposes the weak key derivation | Stage 7 | Stage 7 |
| S-15 | Admin credential | inside the S-13 vault | Home-rolled crypto only | Stage 7 | Stage 8 |
| S-16 | Sudo maintenance helper | internal : `/usr/local/bin/meridian-maint` + sudoers for `svc-admin` | Relative-path binary call; env not reset; grant limited to `svc-admin`, target root-owned and non-writable (F5) | Stage 8 | Stage 8 |
| S-17 | **Root flag** | internal : `/root/root.txt` | - | Stage 8 | - |

### 7.5 Anti-shortcut and difficulty controls

These controls close unintended shortcuts and hold every stage at medium. They
are binding on the build: a deviation reopens a bypass and is a defect. The build
asserts them (`internal_secrets`, `dmz_artifacts`) and the test harness exercises
them (`tests/solve_all.py`, `tests/negative_shortcuts.py`).

**Gating / anti-shortcut**

- **F1: SQLi is auth-bypass only.** The Stage 1 injection reaches the login
  check and nothing else: every other query is parameterized, the DB account has
  no `FILE` privilege, the driver forbids stacked queries, there is no `UNION`
  output surface, and the web flag lives in no table the login query can reach.
- **F2: Admin panel is server-side gated.** Every admin route, including the
  upload, verifies the admin session server-side. The agent role is rejected.
- **F3: No internal credentials on the DMZ.** `svc-sync` credentials exist only
  inside the Stage 4 capture. No plaintext internal credentials and no SSH keys
  granting internal access are present anywhere on meridian-dmz. The portal DB
  credentials are scoped to the local database and reused nowhere.
- **F4: Vault is permission-gated to `ops-deploy`.** `/opt/vault` is 0700 owned
  by `ops-deploy`. The Stage 5 landing user (`svc-sync`) cannot read it. The only
  path to `svc-admin` is Stage 6 → read the vault as `ops-deploy` → Stage 7.
- **F5: No accidental privilege escalation.** `svc-sync` and `ops-deploy` belong
  to no privilege-prone groups. The `meridian-maint` sudoers entry is restricted
  to `svc-admin`, the binary the helper invokes is root-owned and not writable,
  and no directory in root's PATH is group/other-writable, so the PATH hijack is
  the only route to root.
- **F6: No pre-auth entry.** The notes feature requires the authenticated agent
  session (Stage 1). No attack artifact is served over HTTP.
- **F7: Single SSTI sink.** `render_template_string` is reached only by the
  upload-preview path (Stage 3). The note body is the stored-XSS sink (Stage 2),
  never an SSTI sink.
- **F8: Capture is minimal.** The Stage 4 capture contains only the `svc-sync`
  authentication, no other credential, and not the vault.

**Difficulty controls**

- **F9: Stage 7 is a PIN brute-force.** The single intended solve is
  brute-forcing the short derivation input with `unlock.py` present and readable.
  The AES-CTR nonce is fresh and used once; there is no keystream-reuse path.
- **F10: Stage 6 is a bounded recovery.** The `ops-deploy` credential is
  recoverable two medium ways: present in `meridian-infra` history (committed
  then removed), and in `config/ops.enc` under a short brute-forceable PIN. Both
  resolve to the same credential, and neither reaches past `ops-deploy` (F4), so
  Stage 7 is not skipped.

## 8. Flags

Format: `MERIDIAN{...}`. Three flags, mapped to the chain in Section 7.2.

| Flag | Stage | Location | Earned by |
|------|-------|----------|-----------|
| **Web** | 2 | meridian-dmz, operations dashboard | Hijacking the supervisor session via stored XSS |
| **User** | 5 | meridian-internal, `~/user.txt` | Pivoting from the DMZ with recovered credentials |
| **Root** | 8 | meridian-internal, `/root/root.txt` | PATH-hijacking the root sudo helper |

The web flag is awarded at admin-panel control (Stage 2), which precedes the DMZ
shell (Stage 3): control of the supervisor session is the Stage 2 objective, and
the shell is a separate capability earned in Stage 3.

## 9. Detection coverage

Every red-team step is paired with an expected detection on meridian-defender.
After capturing a flag, the player verifies whether the activity was detected and
tunes the rule against the raw telemetry.

| Stage | Expected signal | Primary source |
|-------|-----------------|----------------|
| 1: SQLi | SQL metacharacters in `/login` POST; `outcome=bypass` | Portal app log + Suricata HTTP |
| 2: Stored XSS | Stored script payload; supervisor area reached by a non-browser client; bot egress | Portal app log + Suricata (replay) |
| 3: Polyglot SSTI | Web stack spawns a shell as `portal` | auditd (`meridian_shell`) |
| 4: PCAP | `portal` reads `/var/backups/ops`; cleartext FTP on the wire | auditd (`meridian_backup`) + Suricata (replay) |
| 5: Pivot | East-west SSH DMZ→internal as `svc-sync` | sshd + Suricata flow |
| 6: git host | `svc-sync` reads the meridian-infra checkout; SSH pivot to `ops-deploy` | auditd (`meridian_repo`) + sshd |
| 7: AES-CTR | Read of `/opt/vault`; SSH pivot to `svc-admin` | auditd (`meridian_vault`) + sshd |
| 8: PATH hijack | Sudo helper invoked; root exec from a user-writable path | sudo + auditd (`meridian_rootexec`) |

Stages 1-5 and 8 produce network and/or host signal that fires on the live range.
Stages 6-7 are offline cryptanalysis with little network signal by design, so the
detectable signal there is host file-access and the credential-use chain. Every
stage has at least one host-based detection that fires live; the two Suricata
signatures with no live traffic in this chain (the cookie beacon and the static
cleartext FTP) fire on `make replay`. Full rule-to-technique detail is in
`services/defender/ATTACK-MAP.md`.

## 10. Software stack

All components are free and open-source (C1).

| Component | Choice |
|-----------|--------|
| Hypervisor | VMware (Workstation / Fusion) |
| Reverse proxy (dmz) | Nginx |
| Application (dmz) | Flask + Gunicorn |
| Wiki (internal) | DokuWiki |
| Git server (internal) | Gitea |
| SIEM (defender) | Wazuh single-node (manager + indexer) |
| Network IDS (defender) | Suricata |
| Guest OS | Debian 12 |

Wazuh is used rather than ELK because a single-node Wazuh fits the Lite-mode
defender budget, whereas Elasticsearch's heap alone would push the host toward
the 16 GB ceiling. Exact versions are pinned in
`infra/ansible/group_vars/all/versions.yml`.

## 11. Build and reproducibility

- All three VMs are provisioned from version-controlled configuration (Packer for
  the base box, Vagrant for lifecycle, Ansible for provisioning), so the
  environment is reproducible from scratch.
- Every flag and secret derives from a single per-build seed (`artifacts/derive.py`)
  with HMAC-SHA256. The seed lives only in `artifacts/chain.yml` (gitignored) and
  is never placed on a VM; a new seed reshuffles every secret.
- The isolated segment is created in VMware as host-only / private with no NAT,
  and a seal step removes build-time internet so the finished VMs reach only the
  segment.
- Lite mode is the default profile; Full mode raises the allocations for a larger
  host.
