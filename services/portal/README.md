# DMZ portal

Flask application behind Nginx on meridian-dmz. Carries three intentional
vulnerabilities across Stages 1-3 (see `app.py` and docs/DESIGN.md §7.3):
SQLi login (1), stored XSS in notes (2), and the admin label-template upload
whose preview renders the file via `render_template_string` — SSTI (3).

The three must read as one coherent, deliberately weak application rather than a
vuln checklist (DESIGN §12.1 item 4), and each is bound by a §7.5 control:
F1 (SQLi scope), F2 (admin gating), F6 (auth required), F7 (single SSTI sink).

Dependencies are pinned in `requirements.txt`.
