# Offline queries: one per stage

Run from `services/defender/`. Each line finds the stage's event in the dataset,
matching the field the deployed Wazuh/Suricata rule keys on (see `../ATTACK-MAP.md`).

```bash
# Stage 1: SQLi login bypass (portal rule 100101 keys on sqli=1)
grep -E 'event=login .*outcome=bypass.*sqli=1' dataset/portal.log
jq -c 'select(.alert.signature=="MERIDIAN SQLi login bypass")' dataset/suricata-eve.json

# Stage 2: stored XSS (100111) + cookie replay (100112)
grep -E 'event=note_create .*xss=1' dataset/portal.log
grep -E 'event=admin_access .*replay=1' dataset/portal.log
jq -c 'select(.alert.signature=="MERIDIAN adminbot egress")' dataset/suricata-eve.json

# Stage 3: RCE: the web stack (gunicorn) spawns a shell (auditd key meridian_shell, 100121)
grep -E 'key="meridian_shell".*comm="sh".*ppid_comm="gunicorn"' dataset/audit-dmz.log

# Stage 4: cleartext FTP creds (Suricata) + backup read (auditd key meridian_backup, 100132)
jq -c 'select(.alert.signature=="MERIDIAN cleartext FTP credentials")' dataset/suricata-eve.json
grep -E 'key="meridian_backup".*name="/var/backups/.*".*uid="portal"' dataset/audit-dmz.log

# Stage 5: lateral SSH (sshd 100141 / Suricata 100142)
grep -E 'Accepted .* for svc-sync from 10\.10\.10\.10' dataset/auth-internal.log
jq -c 'select(.alert.signature=="MERIDIAN east-west SSH dmz to internal")' dataset/suricata-eve.json

# Stage 6: git repo read (auditd key meridian_repo, 100151) + SSH pivot to ops-deploy (100152)
grep -E 'key="meridian_repo".*name="/opt/src/meridian-infra/.*".*uid="svc-sync"' dataset/audit-internal.log
grep -E 'Accepted .* for ops-deploy from 10\.10\.10\.10' dataset/auth-internal.log

# Stage 7: vault read (auditd key meridian_vault, 100161) + SSH pivot to svc-admin (100162)
grep -E 'key="meridian_vault".*/opt/vault' dataset/audit-internal.log
grep -E 'Accepted .* for svc-admin from 10\.10\.10\.10' dataset/auth-internal.log

# Stage 8: sudo helper (sudo 100171) + root exec from the hijacked tar (auditd key meridian_rootexec, 100173)
grep -E 'COMMAND=/usr/local/bin/meridian-maint' dataset/auth-internal.log
grep -E 'key="meridian_rootexec".*euid=0.*comm="tar"' dataset/audit-internal.log
```
