# Stage 6 — ops-deploy recovery (git host)

**Stub.** Full walkthrough added in the build phase.

As of DESIGN v1.1, Stage 6 lives on the internal git server (the `meridian-infra`
repo in `/opt/src`, readable by svc-sync after the pivot). The standalone XOR
blob is retired.

- **Goal:** recover the ops-deploy credentials.
- **Path A — history:** `git log -p -- deploy/release.sh` surfaces the
  credential an engineer hardcoded and later removed (commit "Automate deploy
  auth…", removed in SEC-214).
- **Path B — encrypted config:** `config/ops.enc` uses a weak KDF (salt + 4-digit
  PIN, shown in `deploy/unseal.py`); brute the PIN and decrypt. Both paths yield
  the same credential.
- **Hand-off:** ops-deploy → read the gated `/opt/vault` (Stage 7).
- **Control:** F4 — svc-admin's vault stays gated to ops-deploy, so this does
  not skip a stage.
- **Detection:** read of the repo/backup store by svc-sync; switch to ops-deploy.
- **Solver:** `solutions/solvers/solve_git_history.py`.
