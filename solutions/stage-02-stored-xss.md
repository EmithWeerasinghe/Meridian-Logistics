# Stage 2 — Stored XSS with an admin bot

**Stub.** Full walkthrough added in the build phase.

- **Goal:** reach the admin panel and capture the web flag.
- **Path:** file a ticket with a stored-XSS payload that exfiltrates the admin
  bot's session cookie to a listener on the operator workstation; replay it.
- **Hand-off:** admin panel access (web flag) → the template upload (Stage 3).
- **Control:** F2 (admin gated server-side), F7 (single SSTI sink elsewhere).
- **Detection:** stored script payload in web logs; admin bot egress to a
  non-portal host.
