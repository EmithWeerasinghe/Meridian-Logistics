# Stage 7: AES-CTR vault with a weak key derivation

As `ops-deploy` (and only as `ops-deploy`, since `/opt/vault` is 0700 owned by
that account) the attacker can read a small encrypted store, `secrets.bin`,
alongside the program that unlocks it, `unlock.py`. The wrapper shows the key is
derived from a public salt and a short numeric PIN with no real KDF, so the
intended solve is to brute-force the PIN.

- **Goal:** recover the `svc-admin` credentials from the vault.
- **Hand-off:** `svc-admin` is the account permitted to run the Stage 8 sudo
  helper.
- **Control:** F9, the single intended solve is the PIN brute-force; the AES-CTR
  nonce is fresh and used once, so there is no keystream-reuse shortcut.
- **Detection:** rule 100161 (the vault read under `/opt/vault`, dedicated key
  `meridian_vault`) and rule 100162 (the SSH login as `svc-admin` from the DMZ).

## Intended exploit

Read the derivation from `unlock.py`: `key = sha256(salt + pin)[:16]`, with
`salt = "meridian-vault"` and a 4-digit PIN. The search space is 10,000, so try
every PIN. The intended solver [`solvers/solve_aesctr.py`](solvers/solve_aesctr.py)
does exactly this:

```bash
python solvers/solve_aesctr.py /opt/vault/secrets.bin
# PIN <pin> -> svc-admin:<password>
```

(Equivalently, call `unlock.py <pin> /opt/vault/secrets.bin` once the PIN is
known.) Switch to the account (`ssh svc-admin@10.10.10.20` from the DMZ).

## Why the other routes are dead ends

| Attempt | Result |
|---------|--------|
| Read the vault as `svc-sync` | denied, the directory is 0700 `ops-deploy` (F4) |
| Exploit CTR keystream reuse | the nonce is fresh per build and used once; there is no reuse to exploit (F9) |
| Find `svc-admin` elsewhere | the credential exists only inside the vault |

## Mitigation (for the write-up)

Derive keys with a real password-based KDF (argon2/scrypt/PBKDF2) over a secret
with real entropy, not a 4-digit PIN; do not ship the unlock wrapper beside the
data it protects.
