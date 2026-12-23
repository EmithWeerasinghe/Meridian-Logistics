# Stage 6: Credential recovery from Git history

The team keeps its deployment automation in the internal `meridian-infra`
repository, and `svc-sync` can read a working copy under `/opt/src`. The history
shows a deploy credential an engineer once hardcoded into a release script and
later removed; removal does not erase history. The same secret also sits in
`config/ops.enc`, encrypted under a weak key derivation (a public salt plus a
short PIN). Either path recovers the `ops-deploy` credential.

- **Goal:** recover the `ops-deploy` credentials.
- **Hand-off:** `ops-deploy` is the only account that can read the Stage 7 vault.
- **Control:** F4 / F10, both recovery paths yield the same `ops-deploy`
  credential and nothing further; the vault stays gated to `ops-deploy`, so no
  stage is skipped.
- **Detection:** rule 100151 (the `svc-sync` read of the `meridian-infra`
  checkout, dedicated key `meridian_repo`) and rule 100152 (the SSH login as
  `ops-deploy` from the DMZ).

## Intended exploit: two paths

**Path A: history.** The credential was committed, then removed in commit
"SEC-214". `git log -p` on the deploy script surfaces the removed line:

```bash
git -C /opt/src/meridian-infra log -p -- deploy/release.sh
# +OPS_DEPLOY_PW="<password>"
```

**Path B: encrypted config.** `config/ops.enc` is AES-CTR with the key derived
from `sha256(salt + PIN)`, where the PIN is a 4-digit code and the scheme is
shown in `deploy/unseal.py`. Brute-force the PIN and decrypt. Both paths are
scripted in [`solvers/solve_git_history.py`](solvers/solve_git_history.py):

```bash
python solvers/solve_git_history.py /opt/src/meridian-infra
```

With the credential, switch to the account (`ssh ops-deploy@10.10.10.20` from the
DMZ, or `su ops-deploy`).

## Why the other routes are dead ends

| Attempt | Result |
|---------|--------|
| Read the vault as `svc-sync` to skip ahead | denied, `/opt/vault` is gated to `ops-deploy` (F4) |
| Expect the git host to yield a higher account | both paths resolve to the same `ops-deploy` credential and no further (F10) |
| Find the root flag in the repo or vault payloads | neither contains it; the chain still requires Stages 7-8 |

## Mitigation (for the write-up)

Treat any committed secret as compromised and rotate it: removing it from the
current tree does not remove it from history; rewrite history and rotate. Replace
the home-rolled salt+PIN derivation with a real secrets manager, not another weak
KDF.
