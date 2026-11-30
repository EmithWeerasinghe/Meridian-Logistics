# Offline queries — one per stage

Run from `services/defender/`. Each line finds the stage's event in the dataset.

```bash
# Stage 1 — SQLi login bypass
grep -E "outcome=bypass|' OR |UNION SELECT" dataset/portal.log
jq -c 'select(.alert.signature=="MERIDIAN SQLi login bypass")' dataset/suricata-eve.json

# Stage 2 — stored XSS + cookie replay
grep -E "note_create.*(xss=1|<script)" dataset/portal.log
grep -E "admin_access.*ua=(python|curl)" dataset/portal.log
jq -c 'select(.alert.signature=="MERIDIAN adminbot egress")' dataset/suricata-eve.json

# Stage 3 — RCE (gunicorn spawns a shell)
grep -E 'meridian_exec.*comm="sh".*ppid_comm="gunicorn"' dataset/audit-dmz.log

# Stage 4 — cleartext creds + backup read
jq -c 'select(.alert.signature=="MERIDIAN cleartext FTP credentials")' dataset/suricata-eve.json
grep -E 'meridian_file.*name="/var/backups/.*".*uid="portal"' dataset/audit-dmz.log

# Stage 5 — lateral SSH
grep -E "Accepted .* for svc-sync from 10\.10\.10\.10" dataset/auth-internal.log

# Stage 6 — git repo read + pivot
grep -E 'meridian_file.*name="/opt/src/meridian-infra/.*".*uid="svc-sync"' dataset/audit-internal.log
grep -E "session opened for user ops-deploy by svc-sync" dataset/auth-internal.log

# Stage 7 — vault unlock + pivot
grep -E 'meridian_exec.*exe="/opt/vault/unlock.py"' dataset/audit-internal.log
grep -E "session opened for user svc-admin by ops-deploy" dataset/auth-internal.log

# Stage 8 — sudo helper + root exec from a user-writable path
grep -E "COMMAND=/usr/local/bin/meridian-maint" dataset/auth-internal.log
grep -E 'meridian_exec.*euid=0.*exe="/(tmp|home|dev/shm)/' dataset/audit-internal.log
```
