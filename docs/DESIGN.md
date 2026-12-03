# Meridian Logistics — Design Document

**Status:** FROZEN (v1.1) — 2026-11-30. Design locked; any change requires a new version and re-review.
**Last updated:** 2026-11-30
**Document role:** Single source of truth. All build, content, and infrastructure
decisions for the Meridian Logistics CTF are defined here. Any other document
(scripts, provisioning files, write-ups) must conform to this one. Where a
downstream artifact disagrees with this document, this document wins until it is
explicitly amended.

---

## 1. Overview

Meridian Logistics is a single-player, **medium-difficulty purple-team**
Capture-the-Flag (CTF) exercise. It presents a small, self-contained corporate
network for a fictional logistics company. The player works both sides of the
engagement:

- **Red (offensive):** enumerate, exploit, and move laterally across the
  environment to capture flags.
- **Blue (defensive):** observe the resulting telemetry on a dedicated
  monitoring host, confirm that attacker activity is detected, and validate or
  tune the pre-deployed detections.

The exercise is designed to be completed by one person on a single laptop. It
has no scoring server, no team infrastructure, and no dependence on external
network services.

### 1.1 Design intent

The scenario rewards the player for connecting offensive actions to defensive
signal. Each flag is paired with an expected detection outcome so the player can
verify, after capturing a flag, whether the activity that earned it was visible
to the defender host, and validate the detection that fires on it.

---

## 2. Goals and non-goals

### 2.1 Goals

- Deliver a coherent, realistic attack path at **medium** difficulty.
- Exercise both offensive tradecraft and detection engineering in one package.
- Run entirely on commodity hardware (see Section 6).
- Be fully reproducible from version-controlled provisioning.

### 2.2 Non-goals (hard constraints)

These constraints are fixed and must not be exceeded without an explicit
amendment to this document:

| # | Constraint | Rule |
|---|------------|------|
| C1 | **Licensing** | Free / open-source components only. No trial licenses, no paid tiers, no components that require a commercial key to function. |
| C2 | **VM count** | Exactly three VMs. No additional VMs (no separate database host, no jump box, no attacker VM beyond the player's own host). |
| C3 | **Players** | Single-player only. No multiplayer, no shared state, no scoring/leaderboard service. |
| C4 | **Difficulty** | Nothing harder than medium. No chained zero-day-style exploitation, no obscure/esoteric steps, no steps that depend on guessing. |
| C5 | **Hardware** | Must run in **Lite mode** on a 16 GB RAM laptop with approximately 150 GB free disk. |
| C6 | **Hypervisor** | VMware, isolated (host-only / private) network segment. |
| C7 | **Tone** | All player-facing and internal documentation uses a neutral, professional voice. |

---

## 3. Difficulty and scope

**Target rating: Medium.**

Characteristics that keep it at medium:

- Entry point is discoverable through standard enumeration; no credential
  guessing or brute force is required to begin.
- Each step has a signposted, deterministic path. Exploitation uses known,
  well-documented techniques rather than novel research.
- Lateral movement relies on realistic artifacts (reused credentials, secrets
  left in configuration or version-control history) rather than kernel exploits.
- No step requires custom exploit development or binary reverse engineering
  beyond trivial inspection.

> **Blueprint merge note:** The specific vulnerability classes, the exact
> ordering of the kill chain, and per-step hints are expected to be defined (or
> refined) by the blueprint. Sections 7 and 8 below hold provisional defaults
> and are marked accordingly. Conflicts between these defaults and the blueprint
> will be flagged in Section 12, not silently overwritten.

---

## 4. Architecture

### 4.1 Hosts

Three virtual machines on a single isolated VMware network segment:

| VM | Role | Primary stack |
|----|------|---------------|
| **meridian-dmz** | Internet-facing perimeter host; initial foothold | Nginx (reverse proxy) → Flask application |
| **meridian-internal** | Internal services; lateral-movement target | Internal wiki + Git server |
| **meridian-defender** | Monitoring / detection host (blue side) | SIEM/EDR + network IDS (Suricata) |

No other VMs exist. The player's own laptop/host acts as the operator
workstation and connects to the isolated segment.

### 4.2 Network topology

```
                 host-only / private VMware segment (isolated, no NAT)
   ┌───────────────────────────────────────────────────────────────────┐
   │                                                                     │
   │   [meridian-dmz]  ────────────  [meridian-internal]                 │
   │    Nginx + Flask                 Wiki + Git                         │
   │        │                              │                             │
   │        └──────────────┬───────────────┘                            │
   │                       │ (span/mirror or host-based agents)          │
   │                 [meridian-defender]                                 │
   │                  SIEM + Suricata                                    │
   │                                                                     │
   └───────────────────────────────────────────────────────────────────┘
                       │
             operator workstation (player's host)
```

- The segment is **isolated**: no NAT, no bridge to the physical LAN, no
  outbound internet from the VMs. This keeps the exercise self-contained and
  prevents accidental exposure.
- `meridian-dmz` is reachable from the operator workstation (the simulated
  "external" entry point).
- `meridian-internal` is **not** directly reachable from the operator
  workstation; it is reached only by pivoting through `meridian-dmz`.
- `meridian-defender` collects telemetry from both service hosts.

> **Open decision (D1):** Network visibility method for Suricata — port
> mirroring at the hypervisor/virtual switch vs. host-based packet forwarding.
> See Section 12.

### 4.3 Addressing

> **Blueprint merge note:** Static IP assignments, subnet, and hostname-to-IP
> mapping are provisional and expected from the blueprint. Placeholder scheme:

| Host | Role | IP (placeholder) |
|------|------|------------------|
| meridian-dmz | perimeter | `10.10.10.10` |
| meridian-internal | internal | `10.10.10.20` |
| meridian-defender | monitoring | `10.10.10.30` |
| operator workstation | player | `10.10.10.1` |

Subnet placeholder: `10.10.10.0/24` (private, isolated).

---

## 5. Virtual machine specifications

### 5.1 meridian-dmz (perimeter / foothold)

- **Role:** Public-facing web host. Holds the initial vulnerability that grants
  the first foothold.
- **Stack:** Nginx terminates HTTP(S) and reverse-proxies to a Flask
  application running behind it (e.g., via Gunicorn/uWSGI).
- **Guest OS:** Linux (distribution TBD — see Section 10).
- **Purpose in kill chain:** external enumeration → web exploitation → foothold
  on the host → discovery of internal credentials/paths.

### 5.2 meridian-internal (internal services / lateral movement)

- **Role:** Internal collaboration services reachable only after pivoting from
  the DMZ.
- **Stack:** an internal wiki and a Git server. Intended to carry realistic
  artifacts: documentation that leaks internal structure, and a Git repository
  whose history or configuration exposes secrets enabling further access.
- **Guest OS:** Linux (distribution TBD — see Section 10).
- **Purpose in kill chain:** lateral movement, credential reuse, secrets
  recovery, privilege escalation to the final flag.

> **Open decision (D2):** Wiki software (e.g., DokuWiki, Wiki.js, MediaWiki) and
> Git server software (e.g., Gitea, GitLab CE). Gitea and DokuWiki are the
> lightweight-leaning candidates and better fit the Lite-mode budget; final
> choice deferred to the blueprint. See Section 12.

### 5.3 meridian-defender (monitoring / blue side)

- **Role:** Detection and monitoring host. Receives host telemetry and network
  traffic, and is where the player performs the blue-team portion.
- **Stack:** a SIEM/EDR platform **plus** Suricata for network intrusion
  detection.
- **Guest OS:** Linux (distribution TBD — see Section 10).
- **Purpose in exercise:** validate detections for each red-team action, and tune
  or extend the pre-deployed rules.

> **Open decision (D3) — unresolved per the brief:** The brief specifies
> "**Wazuh or ELK** + Suricata." These are not silently reconciled here. Both
> are carried as candidates with a recommendation, pending the blueprint and an
> explicit decision:
>
> - **Wazuh** — lighter single-node footprint; integrates HIDS/agent telemetry
>   and a rules engine; generally the better fit for Lite mode on 16 GB RAM.
> - **ELK (Elasticsearch/Logstash/Kibana)** — heavier memory footprint; more
>   flexible for custom dashboards and detection content.
>
> **Provisional recommendation:** Wazuh for Lite-mode compatibility (Section 6).
> This is flagged, not decided. See Section 12 (D3).

---

## 6. Resource budget (Lite mode)

**Target host:** 16 GB RAM, ~150 GB free disk.

Lite mode is the mandatory baseline profile. It trades retention, index size,
and background processing for a footprint that fits the target laptop while
leaving headroom for the host OS and the operator's tools.

### 6.1 RAM allocation (provisional, Lite mode)

Assume the host OS and operator tooling reserve roughly 4–5 GB, leaving
~11–12 GB for the three guests.

| VM | Lite-mode RAM (provisional) | Notes |
|----|-----------------------------|-------|
| meridian-dmz | 1.5 GB | Nginx + Flask are light. |
| meridian-internal | 2 GB | Wiki + Git; depends on D2 choices. |
| meridian-defender | 4–5 GB | Dominant consumer; depends on D3 choice. Wazuh single-node fits better than ELK at this budget. |
| **Total (guests)** | **~7.5–8.5 GB** | Leaves headroom on a 16 GB host. |

> If ELK is selected (D3), the defender allocation realistically rises toward
> 6–8 GB and the total approaches the practical ceiling for a 16 GB host. This
> is a key input to the D3 decision and is flagged in Section 12.

### 6.2 Disk allocation (provisional)

| VM | Thin-provisioned disk (provisional) |
|----|-------------------------------------|
| meridian-dmz | 15–20 GB |
| meridian-internal | 20–25 GB |
| meridian-defender | 30–40 GB (index/log storage, capped retention in Lite mode) |
| Snapshots / overhead | remainder |

Total is expected to sit comfortably within the ~150 GB budget with room for
VMware snapshots. Retention on the defender host is capped in Lite mode to
protect disk headroom.

### 6.3 Lite-mode principles

- Minimal/headless guest installs; no desktop environments on service hosts.
- Capped log/index retention on the defender.
- Single-node SIEM deployment (no clustering).
- Snapshots used sparingly and pruned between sessions.

---

## 7. Scenario and attack path (provisional)

> **Status note:** FROZEN at v1.1 (2026-11-30). The 8-stage chain (Sections
> 7.2–7.5) is locked. v1.1 moved Stage 6 onto the internal git server (a
> credential committed then removed, plus a weak-KDF `config/ops.enc`) and
> retired the standalone XOR blob; the ten §7.5 controls remain binding, with
> F10 updated. Remaining open parameters (addressing, software choices D1–D4,
> concrete credential values) are build-time items that must not alter the chain
> or weaken a §7.5 control. Any change to the chain itself requires a new version.

### 7.1 Narrative framing

Meridian Logistics operates a customer-facing web portal (meridian-dmz) and
internal collaboration services (meridian-internal). The player is positioned as
an operator assessing the perimeter and then working inward, while the security
team's monitoring stack (meridian-defender) records the engagement.

### 7.2 Attack chain overview (8 stages, 3 flags)

Seven of the eight stages reuse techniques carried over from an earlier
environment, chained so each stage's output feeds the next — none is a
standalone challenge. **Stage 5 is the connective pivot added to join the DMZ
and internal halves.** Stages 1–4 run on meridian-dmz; Stages 5–8 run on
meridian-internal.

| # | Stage | Host | Technique | Yields |
|---|-------|------|-----------|--------|
| 1 | SQLi login bypass | dmz | Auth-bypass SQL injection | Support-agent access |
| 2 | Stored XSS + admin bot | dmz | Stored XSS → cookie theft | Admin panel · **WEB FLAG** |
| 3 | Polyglot image upload | dmz | Magic-byte bypass → Jinja2 SSTI | Shell on dmz (portal user) |
| 4 | PCAP credential recovery | dmz | Cleartext-protocol capture analysis | Internal pivot credentials |
| 5 | Pivot to internal *(added)* | dmz→internal | Credential reuse over SSH | User shell · **USER FLAG** |
| 6 | Git-history recovery | internal | Committed-then-removed credential / weak-KDF config | ops-deploy credential |
| 7 | AES-CTR weak key derivation | internal | Weak KDF / nonce reuse | Admin-account credential |
| 8 | env/PATH hijack via sudo helper | internal | PATH hijack of a root sudo helper | Root · **ROOT FLAG** |

Full per-stage design is in Section 7.3; every credential and secret is
catalogued in Section 7.4.

### 7.3 Stage-by-stage design

Each stage lists what the player finds, what it hands to the next stage, the
intended solution, the realistic mistake it teaches, and the blue-team detection
it should trigger.

#### Stage 1 — SQLi login bypass (meridian-dmz)

- **Player finds:** The customer shipment-tracking portal exposes a login form
  at `/login`. The authentication query concatenates the submitted username and
  password directly into SQL.
- **Hands to next stage:** An authenticated session as a low-privilege **support
  agent** (`agent01`), which exposes the internal ticket-review queue used in
  Stage 2.
- **Intended solution:** Submit an auth-bypass payload (e.g.
  `agent01' -- ` or `' OR '1'='1' -- `) after identifying the quote context and
  comment syntax. No password needed; no brute force.
- **Realistic mistake it teaches:** String-concatenated SQL in the auth path; no
  parameterized queries / prepared statements.
- **Blue-team detection:** Suricata HTTP rule + Nginx/Flask access log flag SQL
  metacharacters (`'`, `--`, `OR 1=1`) in the `/login` POST body; SIEM alerts on
  an authentication success with no preceding valid credential exchange.

#### Stage 2 — Stored XSS with an admin bot (meridian-dmz)

- **Player finds:** The ticket queue lets an agent file a ticket whose body is
  later opened by an administrator. A scheduled headless-browser "admin bot" on
  dmz periodically reviews new tickets; the ticket body is stored and rendered
  without output encoding.
- **Hands to next stage:** The admin bot's session cookie, granting access to
  the **portal admin panel**, where the **web flag** is displayed.
- **Intended solution:** File a ticket containing a stored XSS payload that reads
  `document.cookie` and beacons it to a listener on the operator workstation
  (reachable on the isolated segment). Replay the admin cookie to open the admin
  panel.
- **Realistic mistake it teaches:** No output encoding / auto-escape disabled;
  session cookie without `HttpOnly`; no CSP; trusting an internal "staff reviews
  submitted content" workflow.
- **Blue-team detection:** The admin bot (headless browser) makes an outbound
  request to a non-portal host — visible as host process + network egress from
  dmz (Suricata). Web logs show stored `<script>`/event-handler content. SIEM
  correlation: agent-submitted content immediately followed by admin-session
  activity from a new source address.

#### Stage 3 — Polyglot image upload → SSTI (meridian-dmz)

- **Player finds:** The admin panel has a "branding/label template" upload that
  validates files by image magic bytes (`GIF89a`). A "preview" feature renders
  the uploaded file through Jinja2 (`render_template_string`).
- **Hands to next stage:** Remote code execution → an interactive shell as the
  portal service user (`portal`) on meridian-dmz, with filesystem access that
  exposes the Stage 4 packet capture and the Flask config.
- **Intended solution:** Craft a polyglot whose leading bytes form a valid
  `GIF89a` header (passing the magic-byte filter) and whose body contains a
  Jinja2 SSTI payload (`{{ ... }}`). Upload it, then trigger the preview to
  execute the payload and obtain a shell.
- **Realistic mistake it teaches:** File-type validation by magic bytes /
  extension only; rendering untrusted uploads as templates (SSTI); no upload
  sandboxing or render isolation.
- **Blue-team detection:** Upload of an image-typed file containing template
  syntax (web log + content inspection); the Flask/Gunicorn worker spawning a
  child shell process and opening an outbound connection (host telemetry);
  Suricata detects the reverse-shell/egress from dmz to the operator host.

#### Stage 4 — PCAP credential recovery (meridian-dmz)

- **Player finds:** On the dmz host, an operations backup script has left a
  packet capture (e.g. `/var/backups/ops/sync-<date>.pcap`). The capture holds a
  cleartext internal protocol session (FTP or HTTP Basic auth) between dmz and
  meridian-internal for a sync service.
- **Hands to next stage:** Cleartext credentials for the internal sync account
  (`svc-sync`), reused for SSH on meridian-internal (the pivot).
- **Intended solution:** Open the PCAP (Wireshark/tshark), follow the TCP
  stream, and read the cleartext `USER`/`PASS` or decode the Basic-auth header.
- **Realistic mistake it teaches:** Cleartext protocols for internal
  service-to-service auth; retaining captures that embed secrets; credential
  reuse across services.
- **Blue-team detection:** Historical — Suricata would have flagged the original
  cleartext-auth flow; the blue-side task is to confirm the capture's protocol
  and that the cleartext-credential signature exists. The `portal` user reading
  `/var/backups` is itself anomalous (host file-access telemetry).

#### Stage 5 — Pivot to meridian-internal *(added connective stage)*

- **Player finds:** From the dmz shell, internal addressing (Flask config /
  hosts file) and the `svc-sync` credentials recovered in Stage 4.
- **Hands to next stage:** An SSH session on meridian-internal as a
  low-privilege user (credential reuse). The **user flag** sits in that user's
  home directory (`~/user.txt`).
- **Intended solution:** Use the recovered credentials to SSH east-west from dmz
  into meridian-internal, landing unprivileged.
- **Realistic mistake it teaches:** Flat credential reuse between a perimeter
  sync account and an interactive internal login; no segmentation of management
  SSH.
- **Blue-team detection:** East-west SSH dmz→internal (Suricata flow + the SSH
  auth log on internal via the SIEM agent); first-time source address for this
  account; SIEM rule on lateral SSH originating from a DMZ host.

#### Stage 6 — ops-deploy recovery via the git host (meridian-internal)

- **Player finds:** As `svc-sync`, a developer checkout of the internal
  `meridian-infra` repository (`/opt/src/meridian-infra`, readable by the pivot
  user) and the same repo in Gitea. Its history shows a deploy credential an
  engineer hardcoded and a later commit removed; `config/ops.enc` holds the same
  secret under a weak key derivation (salt + short PIN, scheme shown in
  `deploy/unseal.py`).
- **Hands to next stage:** The `ops-deploy` credentials — the only account able
  to read the Stage 7 vault.
- **Intended solution:** Recover the credential either from history
  (`git log -p -- deploy/release.sh` surfaces the removed hardcoded value) or by
  brute-forcing the short PIN and decrypting `config/ops.enc`. Both yield the
  same credential (F10).
- **Realistic mistake it teaches:** Committing a secret and assuming `git rm`
  erases it — it stays in history — compounded by a home-rolled weak key
  derivation on the encrypted config that replaced it.
- **Blue-team detection:** Read/clone of the repo checkout by `svc-sync`
  (host file-access telemetry), followed by a switch to `ops-deploy` (SIEM
  user-pivot correlation). The history mining and PIN brute are offline, so the
  detectable signal is the file access and the credential-use chain (Section 9).

#### Stage 7 — AES-CTR with weak key derivation (meridian-internal)

- **Player finds:** As `ops-deploy` — and **only** as `ops-deploy`, since
  `/opt/vault` is mode 0700 owned by that account (F4) — a small secret vault
  `secrets.bin` encrypted with AES-CTR, plus `unlock.py`, which exposes a weak
  key derivation: the key is derived from a short, guessable value (e.g. a
  hardcoded salt + a 4-digit PIN) with no real KDF.
- **Hands to next stage:** The decrypted password for the `svc-admin` account,
  which is permitted to run the sudo maintenance helper in Stage 8.
- **Intended solution:** Read the derivation from `unlock.py` and brute-force the
  short PIN (the search space is tiny) to recover the key and decrypt the
  `svc-admin` credential. The CTR nonce is **not** reused; brute-forcing the PIN
  is the single intended path (F9).
- **Realistic mistake it teaches:** Weak/guessable key derivation — no real KDF,
  a short secret, no per-record salt — in a home-rolled crypto wrapper shipped
  alongside the data it protects.
- **Blue-team detection:** Host-side — execution of the decryption wrapper and
  the subsequent `su`/SSH to `svc-admin` (process + auth telemetry, SIEM
  correlation). As in Stage 6, the crypto work is offline; the detectable signal
  is the credential-use chain.

#### Stage 8 — env/PATH hijack via a sudo helper (meridian-internal) → root

- **Player finds:** As `svc-admin`, `sudo -l` shows permission to run a
  maintenance helper (`/usr/local/bin/meridian-maint`) as root. The helper
  invokes a system binary by relative name (e.g. calls `tar`/`systemctl` without
  an absolute path), and `sudo` is configured so the caller's environment is not
  reset (`env_reset` relaxed / no `secure_path`).
- **Hands to next stage:** A root shell on meridian-internal. The **root flag**
  is in `/root/root.txt`. (End of chain.)
- **Intended solution:** Place a malicious binary named like the one the helper
  calls early in `PATH` (or set `PATH`/`BASH_ENV`), then run the helper via
  sudo; the planted binary executes as root.
- **Realistic mistake it teaches:** A sudo helper calling binaries by relative
  path; `secure_path` / `env_reset` misconfiguration; granting sudo to a wrapper
  that trusts the caller's environment.
- **Blue-team detection:** A `sudo` invocation of the helper followed by
  root-context execution of a binary from a user-writable path (host exec /
  auditd events); SIEM rule on a root process whose executable path lies under a
  user-writable directory; the sudo log entry itself.

### 7.4 Credentials and secrets catalogue

Every credential, flag, and secret in the chain, where it lives, and what
protects it. Placeholder tokens (`<…>`) are assigned concrete values at build
time and recorded back here.

| ID | Secret / credential | Value (placeholder) | Lives on (host : path / medium) | Weakness | Revealed by | Consumed by |
|----|---------------------|---------------------|--------------------------------|----------|-------------|-------------|
| S-01 | Portal DB app login | `portal_app` / `<db_app_pw>` | dmz : `/opt/portal/instance/config.py` | Plaintext in app config; this DB is the SQLi target; local-DB-scoped, reused nowhere (F3) | Stage 3 (post-shell) | App runtime; context for S1 |
| S-02 | Portal user hashes | `agent01`, `admin`, … | dmz : portal DB `users` table | Hashed, but S1 bypasses auth without cracking | — | — |
| S-03 | Support-agent session | `agent01` web session | dmz : app session / cookie | Granted by SQLi bypass | Stage 1 | Stage 2 |
| S-04 | Admin session cookie | `admin` cookie (no `HttpOnly`) | dmz : admin-bot browser → stolen | No `HttpOnly`/CSP; readable by XSS | Stage 2 | Stage 2→3 |
| S-05 | **Web flag** | `MERIDIAN{web_<…>}` | dmz : admin dashboard | — | Stage 2 | — |
| S-06 | Portal OS user | `portal` (service account) | dmz : OS | RCE via SSTI; no upload sandbox | Stage 3 | Stages 4–5 |
| S-07 | Ops packet capture | `sync-<date>.pcap` | dmz : `/var/backups/ops/` | Retained capture; contains only the `svc-sync` auth (F8) | Stage 3 | Stage 4 |
| S-08 | Internal sync credential | `svc-sync` / `<sync_pw>` | on the wire in S-07; account on internal | Cleartext protocol; reused for SSH; exists only in the PCAP, no copy on dmz (F3) | Stage 4 | Stage 5 |
| S-09 | **User flag** | `MERIDIAN{user_<…>}` | internal : `~svc-sync/user.txt` | — | Stage 5 | — |
| S-10 | Infra git repo | `meridian-infra` history | internal : `/opt/src/` + Gitea (readable by `svc-sync`) | ops-deploy credential committed then removed — recoverable from history (F10) | Stage 5 (reachable) | Stage 6 |
| S-11 | Encrypted ops config | `config/ops.enc` (+ `deploy/unseal.py`) | in the `meridian-infra` repo | AES-CTR, weak KDF (salt + short PIN); same secret as S-10 (F10) | Stage 6 | Stage 6 |
| S-12 | Deploy credential | `ops-deploy` / `<deploy_pw>` | recovered from S-10 / S-11 | Exposed by git history and a weak KDF | Stage 6 | Stage 7 |
| S-13 | AES-CTR vault | `secrets.bin` | internal : `/opt/vault/` (0700 `ops-deploy`) | AES-CTR, weak KDF (short PIN); no nonce reuse; permission-gated (F4, F9) | Stage 6→7 | Stage 7 |
| S-14 | Vault unlock wrapper | `unlock.py` | internal : `/opt/vault/` (0700 `ops-deploy`) | Exposes the weak key derivation | Stage 7 | Stage 7 |
| S-15 | Admin credential | `svc-admin` / `<admin_pw>` | inside the S-13 vault | Home-rolled crypto only | Stage 7 | Stage 8 |
| S-16 | Sudo maintenance helper | `/usr/local/bin/meridian-maint` + sudoers entry for `svc-admin` | internal | Relative-path binary call; env not reset / no `secure_path`; sudoers limited to `svc-admin`, called binary root-owned & non-writable (F5) | Stage 8 | Stage 8 |
| S-17 | **Root flag** | `MERIDIAN{root_<…>}` | internal : `/root/root.txt` | — | Stage 8 | — |

### 7.5 Anti-shortcut and difficulty controls (mandatory)

These constraints close unintended shortcuts and hold every stage at medium.
They are binding on the build: a deviation reopens a bypass and is a defect, not
a style choice. IDs match the v1.0 skeptical review (F1–F10).

**Gating / anti-shortcut:**

- **F1 — SQLi is auth-bypass only.** The Stage 1 injection reaches the login
  check and nothing else: every other query is parameterized; the DB account has
  no `FILE` privilege; the driver forbids stacked queries; there is no `UNION`
  output surface; and the web flag lives in no table the login query can reach.
  No data exfiltration or file primitive comes out of Stage 1.
- **F2 — Admin panel is server-side gated.** Every admin route, including the
  upload, verifies the admin session server-side. The agent role (Stage 1) is
  rejected. No client-trusted role flags or tamperable role cookies.
- **F3 — No internal credentials on dmz.** `svc-sync` credentials exist only
  inside the Stage 4 PCAP. No plaintext internal credentials and no SSH keys
  granting internal access are present anywhere on meridian-dmz. The `portal_app`
  DB credentials are scoped to the local database and reused nowhere.
- **F4 — Vault is permission-gated to `ops-deploy`.** `/opt/vault` (with
  `secrets.bin` and `unlock.py`) is mode 0700 owned by `ops-deploy`. The Stage 5
  landing user (`svc-sync`) cannot read it. The only path to `svc-admin` is
  Stage 6 (recover `ops-deploy`) → read the vault as `ops-deploy` → Stage 7.
- **F5 — No accidental privilege escalation.** `svc-sync` and `ops-deploy`
  belong to no privilege-prone groups (`docker`, `lxd`, `disk`, `adm`, `sudo`).
  The `meridian-maint` sudoers entry is restricted to `svc-admin`; `sudo` is
  patched (no Baron-Samedit-class CVE); the binary the helper invokes is
  root-owned and not writable, so the PATH hijack is the only route to root.
- **F6 — No pre-auth entry.** The ticket queue requires the authenticated agent
  session (Stage 1). No attack artifact (`*.pcap`, `config/ops.enc`, `secrets.bin`)
  is served over HTTP.
- **F7 — Single SSTI sink.** `render_template_string` is reached only by the
  upload-preview path (Stage 3). The ticket body is autoescaped — it is the
  stored-XSS sink (Stage 2), never an SSTI sink.
- **F8 — PCAP is minimal.** The Stage 4 capture contains only the `svc-sync`
  sync-service authentication. No other credential, and not the vault, appears
  in it.

**Difficulty controls:**

- **F9 — Stage 7 is a PIN brute-force.** The single intended solve is
  brute-forcing the short derivation input (e.g. a 4-digit PIN) with `unlock.py`
  present and readable. The AES-CTR nonce/counter is **not** reused; the harder
  keystream-reuse path is removed so the stage is unambiguously medium.
- **F10 — Stage 6 is a bounded recovery.** The `ops-deploy` credential is
  recoverable two medium ways: it is present in `meridian-infra` history
  (committed then removed), and `config/ops.enc` yields it under a short,
  brute-forceable PIN (derivation shown in `deploy/unseal.py`). Both resolve to
  the same credential, and neither reaches past `ops-deploy` (F4), so Stage 7 is
  not skipped.

---

## 8. Flags (provisional)

> **Blueprint merge note:** Flag count, format, placement, and values are
> provisional and expected from the blueprint.

Format: `MERIDIAN{...}`. Three flags, mapped to the chain in Section 7.2.

| Flag | Stage | Location | Earned by |
|------|-------|----------|-----------|
| **Web** | 2 | meridian-dmz — portal admin dashboard | Hijacking the admin session via stored XSS |
| **User** | 5 | meridian-internal — landed user's home (`~/user.txt`) | Pivoting from dmz with recovered credentials |
| **Root** | 8 | meridian-internal — `/root/root.txt` | PATH-hijacking the root sudo helper |

The web flag is awarded at admin-panel control (Stage 2), which precedes the dmz
shell (Stage 3) — see the conflict note in Section 12.1.

---

## 9. Purple-team detection coverage (provisional)

The defining feature of this exercise: every red-team step is paired with an
expected detection on meridian-defender. After capturing a flag, the player
verifies whether the activity was detected and, if not, authors or tunes a
detection.

> **Blueprint merge note:** The detection matrix below is provisional. Exact
> rules, data sources, and expected alerts depend on D3 (SIEM choice) and the
> finalized attack path.

| Stage | Expected signal | Primary source |
|-------|-----------------|----------------|
| 1 — SQLi | SQL metacharacters in `/login` POST; auth success without a valid credential exchange | Suricata HTTP + web logs |
| 2 — Stored XSS | Stored `<script>`/handler payload; admin bot egress to a non-portal host | Web logs + host telemetry (Suricata egress) |
| 3 — Polyglot SSTI | Image-typed upload containing template syntax; Flask worker spawns a shell/child process | Web logs + host telemetry + Suricata |
| 4 — PCAP | Original cleartext-auth flow (FTP/Basic) dmz↔internal; `portal` user reading `/var/backups` | Suricata (historical) + host file-access |
| 5 — Pivot | East-west SSH dmz→internal; first-time source for the account | Suricata flow + internal SSH auth log |
| 6 — git host | `svc-sync` reads/clones the meridian-infra checkout; rapid user pivot | Host file-access + SIEM correlation |
| 7 — AES-CTR | Decrypt-wrapper execution; `su`/SSH to `svc-admin` | Host process + auth telemetry |
| 8 — PATH hijack | sudo helper runs a binary from a user-writable path as root | Host exec/auditd + sudo log |

**Coverage design:** Stages 1–5 and 8 produce network and/or host signal that
should fire. Stages 6–7 are offline cryptanalysis with little network signal by
design — detection there is deliberately host/file-access-based, teaching the
player that at-rest secret handling is caught by endpoint telemetry, not the
wire. All of these detections ship pre-deployed and live-verified on
`meridian-defender`; validating and tuning them against the raw telemetry is the
blue-team objective.

---

## 10. Software stack (free / open-source only)

All components must satisfy constraint C1 (free/open-source, no paid tiers).

| Component | Candidate(s) | Status |
|-----------|--------------|--------|
| Hypervisor | VMware (Workstation Player / Fusion, free tiers) | Fixed (C6) |
| Reverse proxy (dmz) | Nginx | Fixed |
| Application (dmz) | Flask (+ Gunicorn/uWSGI) | Fixed |
| Wiki (internal) | DokuWiki / Wiki.js / MediaWiki | **D2 — open** |
| Git server (internal) | Gitea / GitLab CE | **D2 — open** |
| SIEM/EDR (defender) | Wazuh **or** ELK | **D3 — open (unresolved per brief)** |
| Network IDS (defender) | Suricata | Fixed |
| Guest OS | Linux distribution (TBD) | **D4 — open** |

> **Open decision (D4):** Base Linux distribution for the guests. A single
> lightweight distribution across all three hosts simplifies the build and the
> Lite-mode budget; final choice deferred to the blueprint.

---

## 11. Build and reproducibility

- All three VMs are provisioned from version-controlled configuration so the
  environment is reproducible from scratch.
- The isolated network segment is created in VMware as host-only / private with
  no NAT.
- Lite mode is the default build profile; any heavier profile must be an
  explicit, documented opt-in and must still respect the hardware ceiling (C5).

> **Blueprint merge note:** Provisioning tooling (shell scripts, Ansible,
> packer, etc.) and the exact build sequence are expected from the blueprint.

---

## 12. Open decisions and conflicts

This section tracks every point that is **not yet resolved** and every place
where inputs disagree. Nothing here is silently decided; each item waits for the
blueprint or an explicit choice.

| ID | Item | Options | Provisional lean | Why it matters |
|----|------|---------|------------------|----------------|
| **D1** | Suricata traffic visibility | Virtual-switch port mirror vs. host-based forwarding | Port mirror if the virtual switch supports it | Determines network-detection fidelity |
| **D2** | Internal wiki + Git software | Wiki: DokuWiki / Wiki.js / MediaWiki; Git: Gitea / GitLab CE | DokuWiki + Gitea (lighter) | Gitea is now load-bearing (Stage 6, v1.1); affects Lite-mode budget |
| **D3** | SIEM/EDR platform | **Wazuh or ELK** (per brief, unresolved) | Wazuh (fits Lite mode on 16 GB) | Dominant resource consumer; ELK risks the 16 GB ceiling |
| **D4** | Guest Linux distribution | TBD | Single lightweight distro for all three | Simplifies build and footprint |
| **D5** | Flask vulnerability class | **Decided:** SQLi auth bypass (S1) + stored XSS/admin bot (S2) + polyglot→SSTI upload (S3) | — (closed) | Approved v0.3; three distinct web vulns required on dmz |
| **D6** | Flag count / format / values | TBD | `MERIDIAN{...}` | Defines completion criteria |
| **D7** | IP/subnet scheme | TBD | `10.10.10.0/24` placeholder | Addressing for all hosts |

### 12.1 Conflict and design-tension log

All items below were reviewed and **accepted as-is on 2026-11-30** (v0.3
sign-off). Each carries a follow-up obligation for the build phase.

1. **Web flag placement — accepted.** The web flag is awarded at admin-panel
   control via XSS (Stage 2), ahead of the dmz shell (Stage 3). Confirmed as the
   intended placement.

2. **Admin-bot component — accepted; budget action.** The headless-browser
   "admin bot" on meridian-dmz stands. The v0.1 Lite-mode dmz allocation
   (1.5 GB, Section 6.1) must be revisited at build time to cover it and
   re-checked against C5.

3. **Chain length vs. "medium" (C4) — accepted with a guardrail.** Eight stages
   stand. Overall difficulty is held at medium by keeping each recovery stage
   individually easy: the Stage 6 git recovery (committed-then-removed history or
   a short brute-forceable PIN on `config/ops.enc`) and the short-PIN AES-CTR
   vault (Stage 7). Build content must honour this.

4. **Three web vulns on one app (D5) — accepted.** The dmz Flask app carries
   SQLi, stored XSS, and SSTI-via-upload together. App design must present these
   as one coherent, deliberately weak application rather than a vuln checklist.

5. **Internal services vs. the chain — git is now load-bearing (v1.1).** Stage 6
   lives on the internal git server (`meridian-infra`): a credential committed
   then removed, plus the weak-KDF `config/ops.enc`. The wiki remains realistic
   dressing. Stages 7–8 keep their filesystem artifacts (`/opt/vault`, the sudo
   helper). svc-admin's vault stays gated to `ops-deploy` (F4), so the git host
   yields only `ops-deploy` and skips no stage. The standalone XOR blob is retired.

6. **Credential values — open (build-time).** Section 7.4 lists placeholder
   tokens; concrete secret values are assigned at build time and recorded back
   into 7.4.

---

## 13. Change log

| Version | Date | Summary |
|---------|------|---------|
| v0.1 | 2026-11-30 | Initial draft from base constraints. Provisional defaults marked; decisions D1–D7 opened; awaiting blueprint merge. |
| v0.2 | 2026-11-30 | Added concrete 8-stage attack chain (Sections 7.2–7.4) with per-stage design and a credentials/secrets catalogue; flags mapped to stages (web/user/root); detection matrix expanded to 8 stages; D5 updated; design tensions logged in 12.1. Proposed for approval. |
| v0.3 | 2026-11-30 | 8-stage chain approved as-is. Section 12.1 tensions reviewed and accepted (each with a build-time follow-up); D5 closed. Status moved to Approved. |
| v1.0 | 2026-11-30 | Skeptical review applied: ten anti-shortcut and difficulty controls (F1–F10) added as Section 7.5; Stages 6–7 rewritten (F10 known-plaintext XOR, F9 PIN-brute AES-CTR, nonce-reuse path removed); vault permission-gated to `ops-deploy`; credentials catalogue hardened. **Design FROZEN.** |
| v1.1 | 2026-11-30 | Stage 6 moved onto the internal git server: a credential committed then removed (recoverable from history) plus a weak-KDF `config/ops.enc`, both yielding `ops-deploy`; standalone XOR blob retired. Updated §7.2, §7.3, §7.4 (S-10–S-12), §7.5 (F10), §9, §12.1 (items 3, 5), D2. svc-admin vault stays gated (F4). **Re-frozen at v1.1.** |
