# Tests

`make test` runs two things:

1. **pytest** — `test_controls.py` (§7.5 controls hold on the built VMs) and
   `test_chain.py` (each flag reachable only via its path). These are stubs,
   skipped until wired to a running range.
2. **`solve_all.py`** — the end-to-end harness. It follows the intended
   eight-stage chain over HTTP and SSH, asserts the three flags (web/user/root),
   and runs the **negative tests** — the design-review shortcuts (§7.5 F1–F8)
   that must fail.

## solve_all.py

```
python solve_all.py            # skip-safe: SKIP (exit 0) if no range is reachable
MERIDIAN_E2E=1 python solve_all.py   # require a range; any failure is fatal
python solve_all.py --boot     # vagrant up (lite) first, then run (implies E2E)
```

By default, when no range is up, it SKIPs so `make test` stays green in dev/CI.
It reads the build's flags and credentials from
`artifacts/out/secrets.generated.yml` (or derives them from `artifacts/chain.yml`),
so the range must be built (`make artifacts`) for a real run.

Positive stages assert each flag equals the per-build value. Negatives confirm:
F1 (UNION can't authenticate/escalate), F2 (`/admin` gated), F3 (backup leaks no
privileged creds), F4 (svc-sync can't read the vault), F5 (svc-admin has no
general sudo), F6 (notes require auth; artifacts aren't web-served).

Dependencies are pinned in `requirements.txt`.
