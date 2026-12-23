# Tests

Two layers, run together by `make test`:

1. **pytest**: `test_dashboard.py` and `test_boot.py`.
   - `test_dashboard.py` builds the local console on a temporary database with
     fixed demo flags and checks routes, flag validation, progress persistence,
     duplicate-capture prevention, the hint system, and the server-side
     completion gate. It needs no range and always runs.
   - `test_boot.py` checks the built range's posture over `vagrant ssh`: each VM's
     address, the ports exposed to the segment, pivot-only isolation of internal
     (F3), survival across a reboot, and no outbound internet. It skips cleanly
     when Vagrant or a running range is unavailable.

2. **`solve_all.py`**: the end-to-end harness. It follows the intended
   eight-stage chain over HTTP and SSH, asserts the three flags (web/user/root),
   and runs the negative tests: the §7.5 shortcuts (F1-F8) that must fail.

```
python solve_all.py            # skip-safe: SKIP (exit 0) if no range is reachable
MERIDIAN_E2E=1 python solve_all.py   # require a range; any failure is fatal
python solve_all.py --boot     # vagrant up (lite) first, then run (implies E2E)
```

By default, when no range is up, `solve_all.py` SKIPs so `make test` stays green
in development. It reads the build's flags and credentials from
`artifacts/out/secrets.generated.yml` (or derives them from `artifacts/chain.yml`),
so the range must be built (`make artifacts`) for a real run.

Positive stages assert each flag equals the per-build value. Negatives confirm:
F1 (UNION cannot authenticate or escalate), F2 (`/admin` gated), F3 (the backup
leaks no privileged credentials), F4 (svc-sync cannot read the vault), F5
(svc-admin has no general sudo), F6 (notes require auth; artifacts are not
web-served).

Two further scripts drive a running range for detection work (not part of
`make test`):

- `detect_attack.py`: performs the on-host attacker actions that generate
  defender telemetry, timestamped for correlation.
- `negative_shortcuts.py`: walks each flag's skip paths explicitly and prints
  the command tried, so the evidence shows what was attempted and blocked.
- `benign_traffic.py`: generates benign activity to measure detection false
  positives.

Dependencies are pinned in `requirements.txt`.
