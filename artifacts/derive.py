"""Deterministic per-build secret and flag derivation.

Everything the chain needs — flags, service passwords, the XOR key, the vault
PIN — is derived from a single per-build ``seed`` with HMAC-SHA256. The same seed
reproduces the same range; a new seed reshuffles every secret. Nothing secret is
stored in the repository: only the seed lives in ``chain.yml`` (gitignored), and
the seed never lands on a VM.
"""
import hashlib
import hmac

import yaml

VAULT_SALT = "meridian-vault"   # public: it also appears in unlock.py


def _mac(seed: str, label: str) -> bytes:
    return hmac.new(seed.encode(), label.encode(), hashlib.sha256).digest()


def token(seed: str, label: str, length: int = 12) -> str:
    return _mac(seed, label).hex()[:length]


def flag(seed: str, which: str) -> str:
    return "MERIDIAN{%s_%s}" % (which, token(seed, "flag:" + which, 16))


def password(seed: str, label: str) -> str:
    # Readable and shell-safe (used as Linux and app passwords).
    h = _mac(seed, "pw:" + label).hex()
    return "Mrd-%s-%s" % (h[:6], h[6:10])


def xor_key(seed: str) -> str:
    return token(seed, "xor-key", 12)


def vault_pin(seed: str) -> str:
    return "%04d" % (int.from_bytes(_mac(seed, "vault-pin")[:4], "big") % 10000)


class Secrets:
    """All derived values for one build."""

    def __init__(self, seed: str):
        self.seed = seed
        self.web_flag = flag(seed, "web")
        self.user_flag = flag(seed, "user")
        self.root_flag = flag(seed, "root")
        self.svc_sync = password(seed, "svc-sync")
        self.ops_deploy = password(seed, "ops-deploy")
        self.svc_admin = password(seed, "svc-admin")
        self.portal_admin = password(seed, "portal-admin")
        self.portal_secret_key = token(seed, "portal-secret", 32)
        self.xor_key = xor_key(seed)
        self.vault_pin = vault_pin(seed)
        self.vault_salt = VAULT_SALT
        self.polyglot_ref = token(seed, "polyglot-ref", 10)
        # Git-hosted Stage 6 material (internal host).
        self.git_pin = "%04d" % (int.from_bytes(_mac(seed, "git-pin")[:4], "big") % 10000)
        self.git_salt = "meridian-infra"

    def as_dict(self) -> dict:
        return {
            "web_flag": self.web_flag,
            "user_flag": self.user_flag,
            "root_flag": self.root_flag,
            "svc_sync_password": self.svc_sync,
            "ops_deploy_password": self.ops_deploy,
            "svc_admin_password": self.svc_admin,
            "portal_admin_user": "s.whitfield",
            "portal_admin_password": self.portal_admin,
            "portal_secret_key": self.portal_secret_key,
            "xor_key": self.xor_key,
            "vault_pin": self.vault_pin,
            "vault_salt": self.vault_salt,
            "git_pin": self.git_pin,
            "git_salt": self.git_salt,
        }


def load(config_path: str) -> Secrets:
    with open(config_path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    seed = str(cfg["seed"]).strip()
    if not seed or seed.startswith("REPLACE"):
        raise SystemExit("chain.yml has no real seed — run `make seed` first.")
    return Secrets(seed)
