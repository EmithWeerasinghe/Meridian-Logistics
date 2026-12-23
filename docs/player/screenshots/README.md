# Screenshots

`capture.py` saves screenshots here for the player documentation. It needs a
running range (for the portal pages) and the local dashboard (for the dashboard
pages); it skips any page it cannot reach, so it is safe to run with only one of
them up.

```
pip install -r requirements.txt
python -m playwright install chromium
PORTAL_URL=http://10.10.10.10 DASH_URL=http://127.0.0.1:5000 python capture.py
```

Public pages are captured directly. Authenticated views (the agent portal, the
operations dashboard) require a sign-in step; add one to `capture.py` if you want
those in the docs. Captured images are not committed by default.
