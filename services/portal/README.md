# DMZ portal

Flask application behind Nginx on meridian-dmz. Carries three intentional
vulnerabilities across Stages 1-3 (see `app.py` and docs/DESIGN.md §7.3):
SQLi login (1), stored XSS in notes (2), and the admin label-template upload
whose preview renders the file via `render_template_string`: SSTI (3).

The three are presented as one coherent application rather than a set of
separate test cases, and each is bound by a §7.5 control: F1 (SQLi scope),
F2 (admin gating), F6 (auth required), F7 (single SSTI sink).

Dependencies are pinned in `requirements.txt`.
