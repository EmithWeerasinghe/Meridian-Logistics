# Local player dashboard

A small Flask app the player runs on their own workstation to work the range:
welcome, a stage dashboard, a per-stage challenge view with graded hints,
flag submission, and SQLite-backed progress. It also shows detection coverage.
It is a convenience and scoring tool, not part of the range.

```
pip install -r requirements.txt     # pinned
python app.py                        # http://127.0.0.1:5000
```

## Features

- **Welcome / dashboard / challenge view** — the eight stages, each with a brief
  and three graded hints. **Hint 1 never spoils**; hints reveal one at a time.
- **Flag submission** — the three flags (web/user/root) are validated locally
  against the per-build seed. Resolution order: `MERIDIAN_{WEB,USER,ROOT}_FLAG`
  env vars → `artifacts/out/secrets.generated.yml` → derived from
  `artifacts/chain.yml`. Nothing is sent off the host.
- **Progress** — captured flags and revealed hints persist in
  `instance/progress.db` (SQLite).
- **Detections** — `/coverage` renders `coverage.yml` (which rule fires per
  stage; all eight stages ship pre-deployed and verified on the defender).
- **Reset / shut down / help** — clear progress, stop the server, and usage docs.

Styling is intentionally plain. If flags aren't configured yet, the dashboard
still runs and says so; build the range first so submissions can be validated.
