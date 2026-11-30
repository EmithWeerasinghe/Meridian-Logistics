# Admin bot

Headless Playwright supervisor that signs into the portal and opens the review
queue on a timer, so stored XSS in a shipment note executes in a real admin
session (Stage 2). Free and open-source.

- `bot.py` — one review cycle per run.
- `adminbot.service` / `adminbot.timer` — run it every 60s.
- Credentials and the portal URL come from `adminbot.env` (written at build time
  from `artifacts/chain.yml`). The same supervisor credentials are used by the
  portal's `staff` record.

Browser install (build phase, once per host, offline-mirrored for the isolated
network):

```
.venv/bin/python -m playwright install chromium
```

Dependency is pinned in `requirements.txt`.
