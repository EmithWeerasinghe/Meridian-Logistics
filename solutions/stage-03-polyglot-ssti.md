# Stage 3 — Polyglot image → SSTI

**Stub.** Full walkthrough added in the build phase.

- **Goal:** remote code execution → a shell as `portal` on meridian-dmz.
- **Path:** upload a GIF89a/Jinja2 polyglot (`artifacts/out/polyglot.gif`) that
  passes the magic-byte filter; trigger the preview to render it via
  `render_template_string`.
- **Hand-off:** dmz shell → filesystem access to the Stage 4 PCAP.
- **Control:** F7 — the preview is the only SSTI sink.
- **Detection:** image-typed upload containing template syntax; Flask worker
  spawning a child shell.
