# Stage 1 — SQLi login bypass

**Stub.** Full walkthrough added in the build phase.

- **Goal:** authenticate to the portal as a support agent without credentials.
- **Path:** inject an auth-bypass payload into `/login` (e.g. `agent01' -- `).
- **Hand-off:** agent session → the ticket queue (Stage 2).
- **Control:** F1 — auth-bypass only; no UNION/FILE/stacked-query reach.
- **Detection:** SQL metacharacters in the `/login` POST; auth success without a
  valid credential exchange (Suricata + web logs).
