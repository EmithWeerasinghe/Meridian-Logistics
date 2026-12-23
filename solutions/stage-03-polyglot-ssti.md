# Stage 3: Polyglot upload to SSTI (shell on the DMZ)

The operations dashboard lets a supervisor upload a label-template image, and a
preview feature renders the uploaded file through Jinja2
(`render_template_string`). Upload validation only checks the leading magic
bytes, so a file that begins as a valid GIF and carries a template expression in
its body passes the check and still executes when previewed.

- **Goal:** command execution on `meridian-dmz` as the `portal` service user.
- **Hand-off:** a shell on the DMZ, with filesystem access to the Stage 4
  packet capture under `/var/backups/ops`.
- **Control:** F7, the upload preview is the only `render_template_string` sink
  in the application.
- **Detection:** rule 100121, auditd records the web stack (gunicorn worker)
  spawning a shell as `portal` (dedicated key `meridian_shell`).

## What the attacker sees

With the admin session from Stage 2, `/admin/upload` accepts an image and renders
a preview. The validation rejects anything whose first bytes are not a GIF
header; the preview then renders the file as a template.

## Intended exploit

Craft a polyglot: a valid `GIF89a` header followed by a Jinja2 payload. A trivial
proof that the expression is evaluated:

```
GIF89a...{{7*7}}
```

uploaded and previewed returns `49`. For a shell, reach `os` through the Jinja2
object graph and run a command as the `portal` user:

```
{{ cycler.__init__.__globals__.os.popen('id').read() }}
```

Upload the crafted file and open its preview to execute. From there, a reverse
shell or direct command execution gives an interactive foothold as `portal`.

## Why the other routes are dead ends

| Attempt | Result |
|---------|--------|
| Upload a plain `.py`/`.sh` | rejected, the magic-byte check requires a GIF header |
| Reach the preview without an admin session | 403, the route is admin-gated (F2) |
| Find a second template sink | there is none; the preview is the only one (F7) |

## Mitigation (for the write-up)

Never render uploaded content as a template: serve the file as a static image,
or render it in a sandboxed environment with autoescaping. Validate type by
decoding the image, not by magic bytes alone, and store uploads outside any
template search path.
