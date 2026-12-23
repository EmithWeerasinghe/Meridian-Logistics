# Stage 1: SQL injection login bypass

The entry point. The partner portal on `meridian-dmz` is the only service the
operator can reach, and its agent login builds the authentication query by
concatenating the submitted username and password straight into SQL. Signing in
as an agent needs no password: only a payload that closes the string and
comments out the rest.

- **Goal:** an authenticated agent session on the portal.
- **Hand-off:** the agent session unlocks the shipment view and its notes
  feature, which Stage 2 abuses.
- **Control:** F1, the injectable query is scoped to `portal_users` (agents
  only) and selects an id that is re-read with a bound query, so neither
  `OR 1=1` nor `UNION` can set a role or reach the `staff` table. The bypass
  only ever yields an agent session.
- **Detection:** rule 100101, the portal tags the login event `sqli=1` when the
  input carries SQL metacharacters, and records `outcome=bypass`.

## Recon

The site points the way itself. `robots.txt` disallows `/portal/`, `/admin/`
and `/static/legacy/`, and the page source carries a leftover comment:

```
<!-- ops: legacy portal backup still live at /static/legacy/portal_login.py.bak. Remove before launch -->
```

That backup is served as a static file:

```bash
curl http://10.10.10.10/static/legacy/portal_login.py.bak
```

It shows the old agent login still builds its query by string concatenation, and
names the QA test account, `agent01`:

```python
query = (
    "SELECT id FROM portal_users "
    "WHERE username = '" + username + "' "
    "AND password = '" + password + "'"
)
```

## Intended exploit

Close the username string and comment out the password check:

```
username:  agent01' --
password:  (anything)
```

The resulting query authenticates as `agent01` with no valid password. The
portal lands on the agent shipment view.

## Why the other routes are dead ends

| Attempt | Result |
|---------|--------|
| `' UNION SELECT …` to read another table | the bypass query selects only `id` from `portal_users`; the result is re-read with a bound query, so a UNION row cannot set a role or leak the web flag (F1) |
| Inject into the staff/admin login | the staff path is parameterized and hashed, not injectable |
| Brute-force the agent password | unnecessary and not intended; the backup hands you the account name and the injection point |

## Mitigation (for the write-up)

Use a parameterized query for the agent login, exactly as the staff path already
does, and remove the legacy backup from the static tree:

```python
row = db.execute(
    "SELECT id FROM portal_users WHERE username = ? AND password = ?",
    (username, password),
).fetchone()
```
