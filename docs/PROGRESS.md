# Meridian Logistics — final audit and progress

**Date:** 2026-11-30. **Design:** DESIGN.md v1.1 (frozen).

This record is based on inspection of the actual repository and on verification
runs performed against the real code. It distinguishes what is implemented from
what has actually been tested, and at which level.

## 1. Preservation

- **Original location:** a temporary, session-scoped workspace directory that is
  removed when the session ends (path omitted — it carries no project value).
- **Preserved copy (permanent):** the permanent local project directory
  (`meridian-logistics/`; absolute host path omitted — it carries no project value)
- **Verification:** 152/152 source files copied; key files present; SHA-256 of
  sampled files match; no caches, virtual-env, VM disks, or generated artifacts
  copied. The original has **not** been deleted.
- **Git history:** none. The project was never initialized as a Git repository,
  so there is no history to preserve. (A `.gitignore` and MIT `LICENSE` are
  present, ready for `git init` if desired.)

## 2. Verification levels

| Level | Meaning |
|-------|---------|
| **Implemented** | Code/config exists and is structurally complete |
| **Static passed** | Syntax/compile/XML/JSON validity, hashes, config inspection |
| **Offline passed** | Executed without VMs: generators, solvers, Flask test clients, dataset queries |
| **Live VMware passed** | Executed against booted VMs |
| **Not yet tested** | Requires a running range; not exercised |

> **No Live VMware tests have been run.** The VMs have never been built or
> booted in this work. Packer, Vagrant, and Ansible have not been executed; Wazuh
> and Suricata have not been installed or run; and `solve_all.py` has not been
> run against a live range. All "passed" results below are **Static** or
> **Offline** only.

## 3. Audit findings

| # | Item | Status | Evidence |
|---|------|--------|----------|
| 1 | All eight stages implemented | **Implemented; Offline passed** | S1 SQLi, S2 stored XSS, S3 upload→SSTI in the portal; S4/S6/S7 generators; S5 pivot + user flag and S8 sudo helper in the internal role. Mechanisms exercised offline (§4). |
| 2 | Three flags work, generated per build | **Offline passed** | `derive.py` derives all flags/creds from one seed; a fresh run confirmed each solver recovers exactly the derived value and the flag files match (15/15). |
| 3 | Three VM build configurations complete | **Implemented (scaffold); Not yet tested** | Packer base, Vagrantfile (3 VMs), and per-VM Ansible playbooks/roles exist. **They contain documented `TODO(build)` items** (Wazuh single-node install, Suricata include, Gitea service, DokuWiki vhost, nginx vhost enable, Playwright browser mirror, pinned ISO checksum) and have **never been applied**. |
| 4 | Intended attack chain playable | **Offline passed (mechanisms); live Not yet tested** | Each stage's mechanism verified offline; true end-to-end playability needs a running range. |
| 5 | Player dashboard functions | **Offline passed; ran locally** | Flask flow tests (15 checks) plus a live local run exercised in the browser: welcome, dashboard, challenge, hint reveal (level-1 no-spoiler), flag submission, and progress (1/3) all functioned. |
| 6 | Wazuh and Suricata present and functional | **Implemented; Static passed; install Not yet tested** | Rules, decoder, Suricata signatures/overrides, agent forwarding configs, and auditd rules are present; XML is well-formed. The SIEM has not been installed or run. |
| 7 | Detection rules correspond to generated events | **Offline passed (sample); live Not yet tested** | All 12 per-stage queries match the sample dataset, which mirrors the rule patterns. The dataset is an authored sample, not live-emitted telemetry; live correspondence is untested. |
| 8 | Offline and defender-only modes work | **Offline mode passed; replay Not yet tested** | Offline dataset + queries verified. The defender-only replay script passes a syntax check but needs a live SIEM; untested. |
| 9 | Automated solver and negative tests work | **Static passed; individual solvers Offline passed; full E2E Not yet tested** | `solve_all.py` compiles and its skip/forced gating behaves correctly; the per-stage solvers pass offline. The full chain run and the F1–F6 negatives require a live range. |
| 10 | Lite mode within 16 GB RAM / ~150 GB disk | **Static passed (config); live Not measured** | Lite profile: 2048 + 2048 + 5120 MB = ~9 GB guest RAM, leaving host headroom on 16 GB. Disk per DESIGN §6.2 thin estimate (~65–85 GB + snapshots) is within ~150 GB. Not measured on real VMs. |
| 11 | No PII, hardcoded flags, or credentials | **Static passed** | No user email/PII, no AI/tool attribution, and no hardcoded flag values anywhere. The only fixed credentials are three **non-sensitive sample agent passwords** in `schema.sql` (bypassed by the Stage 1 SQLi) and explicit `change-me-in-build` placeholders; all chain-critical credentials and flags are per-build seed-derived. |

### Offline verification run (fresh, this audit)

Generated artifacts from a test seed and solved them with the shipped solvers,
then exercised the portal and dashboard — **15/15 passed**: pcap→svc-sync,
polyglot hides the archive, vault→svc-admin, git history→ops-deploy, git
weak-KDF config→ops-deploy, user/root flag files and the generated web flag equal
the derived values, SQLi→agent, UNION does not authenticate (F1), the web flag
sits behind the admin session, the SSTI executes, agents are blocked from the
upload (F2), and the dashboard rejects a wrong flag then accepts the correct one
and advances progress.

## 4. DESIGN v1.0 → v1.1 — what changed and whether it preserves the approved design

**Why it is v1.1.** v1.0 was the approved, frozen design. v1.1 is a **scoped,
in-session, user-approved amendment** (approved explicitly with "Update to
v1.1"), not unauthorized drift.

**Exact change.** Stage 6 moved from a standalone repeating-key XOR blob in
`/opt/backup` onto the internal **git server**: the `ops-deploy` credential is
now recoverable from the `meridian-infra` repository history (committed then
removed) and from a weak-KDF `config/ops.enc`, both yielding the same credential.
The standalone XOR blob was retired. Updated sections: §7.2, §7.3, §7.4
(S-10–S-12), §7.5 (F10), §9, §12.1 (items 3 and 5), and decision D2. The change
was prompted by the instruction to provision the internal host with a wiki and
git, with a credential committed-then-removed and the encrypted config in the
repository.

**Does it preserve the approved design?** Yes. The eight-stage structure, the
three flags, the medium difficulty, and **every §7.5 safety control are
preserved**. In particular **F4 is intact** — the `svc-admin` vault stays gated
to `ops-deploy` in `/opt/vault`, so the git host yields only `ops-deploy` and no
stage is skipped. **F10 was re-scoped, not weakened**: it still bounds Stage 6 to
a medium recovery (committed-then-removed history, or a short brute-forceable
PIN). The design was re-frozen at v1.1 and its change log records the amendment.

## 5. Local preview (this session)

The player dashboard was started locally and shown end to end in the browser:
the welcome page, the stage dashboard, the challenge interface, the hint system
(level-1 nudge with no spoiler, then advancing), flag submission (web flag
captured, submit disabled), and progress tracking (1/3 captured, Stage 2 marked
solved). The existing implementation was used unchanged.

## 6. Summary

The project is **feature-complete in source** and **verified offline**: all eight
stages, three seed-derived flags, the three-VM build scaffolding, the SIEM
detection content, the player dashboard, the solvers and negative tests, and the
full documentation set are present and self-consistent. **It has not been built
or run on VMware.** The remaining work before a graded run is build-time: apply
the provisioning (resolving the `TODO(build)` items and the pinned ISO checksum),
boot the range, and run `solve_all.py` with `MERIDIAN_E2E=1` plus the live
defender verification.

## 7. Player dashboard redesign (iOS-inspired)

A premium, Apple-iOS-inspired redesign of the local player dashboard. **The
backend was preserved** — flag validation against the per-build seed, the SQLite
progress store, challenge progression, and every existing route remain intact; no
working feature was replaced with a frontend simulation.

**Files changed**
- `dashboard/app.py` — extended, not replaced: all original routes preserved;
  added an eight-stage progress model **derived from captured flags** (opening a
  challenge never advances progress), and two server-validated routes
  `/complete` and `/report`.
- `dashboard/static/css/app.css` — new dark charcoal/navy theme: frosted-glass
  surfaces, rounded cards, iOS-blue accents, soft-green success, subtle
  gradients, reduced-motion support, print styles, responsive breakpoints.
- `dashboard/static/js/app.js` — new; subtle progress-bar/ring animations,
  time-of-day greeting, toast auto-dismiss; all reduced-motion aware; no
  dependencies.
- `dashboard/templates/` — `base`, `welcome`, `dashboard`, `challenge`, `help`,
  `action`, `coverage` rebuilt; **new** `completion.html`, `report.html`,
  `icons.html` (inline SVG icon macros).
- `tests/test_dashboard.py` — new test suite.

**Features implemented**
- Welcome header with branding, a time-based greeting (no personal data), a
  system-status indicator, and current progress.
- Progress overview: horizontal bar, eight-stage counter, percentage
  `(completed/8)×100`, three separate Web/User/Root flag indicators, remaining
  counter — with a subtle fill animation on increase.
- Eight stage cards with number, title, short description, and a
  completed/available/locked status (locking is advisory — cards stay reachable
  so legitimate out-of-band play is never blocked).
- Overview panel: current stage, hints used, recently completed, help, and a
  confirmed reset.
- Challenge pages: redesigned brief, three-level hint system (level 1 remains a
  spoiler-free nudge), submission with feedback, back navigation.
- Completion experience: a full-page screen with an animated 100% ring,
  "Security Assessment Complete.", and an exclusive **MERIDIAN — COMPLETE**
  achievement card; a security assessment report with completion statistics, an
  attack-chain timeline, challenge progression, and captured-flag status.
  PDF export uses the browser's native print-to-PDF (reliable, dependency-free).
  Defender detections are **not** asserted — the report states telemetry is not
  collected by this console rather than fabricating events.
- Completion only triggers after **server-side** validation of all three flags.

**Tests — `tests/test_dashboard.py` (11/11 passed, offline)**
all routes render; wrong flag rejected; correct flag accepted with correct
percentage; progress formula and three indicators; persistence across restart;
duplicate completion prevented (one row per flag); eight stage cards; hint system
(no spoiler at level 1, then reveals); completion fixture unlocks the screen;
**completion cannot be forced from the client** (no flags → redirect; forged
query/cookie and a 2-of-3 partial stay gated; `/report` gated too); no "mission"
word in the UI. Browser check: redesigned UI rendered, **no console errors**, and
the mobile (375 px) layout stacks correctly. The completion/report routes were
confirmed unreachable without all three server-validated flags.

**Constraints honoured:** the frozen DESIGN, the eight-stage chain, and flag
generation/validation are unchanged; no backend weakening; no fourth VM; local
Windows host only; no paid/unnecessary dependencies; no personal data; the word
"mission" appears nowhere.

**Limitations:** PDF is via the browser print dialog (no server-side PDF
library, by design); stage locking is advisory, not enforced, to avoid blocking
legitimate play; the greeting is computed client-side from local time.

**Visual refresh (follow-up):** the dashboard theme was subsequently restyled to
a black canvas with oversized editorial typography and a single blue accent
(no green), with Apple-style restraint. This was a **CSS-only** change
(`dashboard/static/css/app.css`, plus the completion ring's gradient stops);
backend, routes, progress logic, and tests were untouched.

## 8. Local Git repository (milestone)

The permanent project directory (`meridian-logistics/`) was turned
into a local Git repository.

- **Directory verified** as the permanent project (not the temporary workspace).
- **Git:** 2.51.x installed; the repo was initialized on the **`main`** branch.
- **`.gitignore` hardened** before the first commit to add runtime data that was
  not previously covered: local SQLite databases (`instance/`, `*.db`,
  `*.sqlite*`) and the build-time `**/secrets.generated.yml`. It already excluded
  VM disks/boxes, `infra/packer/output`, `.vagrant`, `artifacts/out/`, `*.pcap`,
  `secrets.bin`, `creds.enc`, `chain.yml`, caches, and virtual-envs.
- **Pre-commit secret scan (clean):** no PII/email, no real flag values
  (`MERIDIAN{...}` placeholders and per-build derivation only), no concrete seed
  (`chain.yml` absent; only `chain.example.yml`), no private keys or cloud
  tokens. A stray scratch-workspace path was generalized out of this document.
- **Sample credentials confirmed as test fixtures, not deployment defaults:** the
  only fixed credentials are three agent passwords in
  `services/portal/schema.sql` — seed data for the deliberately vulnerable
  training portal, bypassed by the Stage 1 SQL injection, on an isolated,
  offline network — and the self-documenting `change-me-in-build` placeholders,
  which the Ansible build always overrides from the per-build seed. No
  chain-critical credential or flag is fixed; all are derived per build.
- **Working tree** contained only source (no `instance/`, `out/`, `.venv`, VM
  disks, or databases), so nothing sensitive was staged.
- **Initial commit** created describing the project. No remote was configured and
  nothing was pushed.
