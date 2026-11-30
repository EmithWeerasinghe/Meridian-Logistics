#!/usr/bin/env python3
"""Build the internal `meridian-infra` git repository for meridian-internal.

Produces a real repo with a believable engineering-team history. One engineer
hardcodes the ops-deploy credential in a deploy script (an early commit); a later
commit removes it and moves the secret into an AES-CTR config encrypted with a
weak key derivation (salt + short PIN). Both the removed commit and the encrypted
config recover the SAME ops-deploy credential, so the git host is the Stage 6
step: svc-sync -> ops-deploy. (svc-admin stays in the gated /opt/vault, Stage 7.)

All values derive from the per-build seed (derive.py).
"""
import argparse
import os
import shutil
import subprocess
import sys
from hashlib import sha256

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if os.path.exists(os.path.join(_p, "derive.py")) and _p not in sys.path:
        sys.path.insert(0, _p)
from derive import load  # noqa: E402

AUTHORS = {
    "priya": ("Priya Nair", "priya.nair@meridian.example"),
    "marcus": ("Marcus Feld", "marcus.feld@meridian.example"),
    "dana": ("Dana Okafor", "dana.okafor@meridian.example"),
    "sam": ("Sam Whitfield", "s.whitfield@meridian.example"),
}


def _git(repo, *args, env=None):
    # A clean, hermetic git environment so the build doesn't depend on the
    # operator's global git config (user identity, templates, hooks, CRLF).
    base = dict(env or os.environ)
    base.setdefault("GIT_CONFIG_GLOBAL", os.devnull)
    base.setdefault("GIT_CONFIG_SYSTEM", os.devnull)
    base.setdefault("GIT_TERMINAL_PROMPT", "0")
    proc = subprocess.run(["git", "-C", repo, "-c", "core.longpaths=true", *args],
                          env=base, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), proc.stderr.strip()))


def _commit(repo, who, when, message):
    name, email = AUTHORS[who]
    env = dict(os.environ,
               GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email, GIT_AUTHOR_DATE=when,
               GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email, GIT_COMMITTER_DATE=when)
    _git(repo, "add", "-A", env=env)
    _git(repo, "commit", "-m", message, env=env)


def _write(repo, rel, text):
    path = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _encrypt_config(ops_cred: str, salt: str, pin: str) -> bytes:
    key = sha256((salt + pin).encode()).digest()[:16]
    nonce = get_random_bytes(8)
    return nonce + AES.new(key, AES.MODE_CTR, nonce=nonce).encrypt(ops_cred.encode())


def build(repo: str, s) -> None:
    if os.path.exists(repo):
        shutil.rmtree(repo)
    os.makedirs(repo)
    _git(repo, "init", "-q", "-b", "main")

    # 1. scaffold
    _write(repo, "README.md",
           "# meridian-infra\n\nInfrastructure and deployment automation for the "
           "Meridian internal services (wiki, git, sync).\n\n## Layout\n"
           "- `deploy/` release and sync helpers\n- `ansible/` host configuration\n"
           "- `ci/` pipeline definitions\n")
    _write(repo, ".gitignore", "*.retry\n__pycache__/\n*.log\n")
    _commit(repo, "priya", "2026-06-12T09:14:00", "Initial infra repo scaffold")

    # 2. deploy helper (no secret yet)
    _write(repo, "deploy/release.sh",
           "#!/usr/bin/env bash\nset -euo pipefail\n# Push the built artifacts to "
           "the internal mirror and restart services.\nTARGET=\"${1:-staging}\"\n"
           "echo \"Deploying to ${TARGET}...\"\nrsync -a ./build/ \"ops@internal:/srv/${TARGET}/\"\n")
    _commit(repo, "marcus", "2026-06-20T15:40:00", "Add staging release helper")

    # 3. CI config
    _write(repo, "ci/pipeline.yml",
           "stages: [lint, test, deploy]\n\nlint:\n  script: shellcheck deploy/*.sh\n\n"
           "deploy:\n  stage: deploy\n  script:\n    - ./deploy/release.sh staging\n  when: manual\n")
    _commit(repo, "dana", "2026-07-02T11:05:00", "Add CI pipeline for lint and manual deploy")

    # 4. the mistake: ops-deploy credential hardcoded
    _write(repo, "deploy/release.sh",
           "#!/usr/bin/env bash\nset -euo pipefail\n# Push the built artifacts to "
           "the internal mirror and restart services.\nTARGET=\"${1:-staging}\"\n"
           f'OPS_DEPLOY_USER="ops-deploy"\nOPS_DEPLOY_PW="{s.ops_deploy}"\n'
           "echo \"Deploying to ${TARGET} as ${OPS_DEPLOY_USER}...\"\n"
           "sshpass -p \"$OPS_DEPLOY_PW\" rsync -a ./build/ "
           "\"${OPS_DEPLOY_USER}@internal:/srv/${TARGET}/\"\n")
    _commit(repo, "marcus", "2026-07-15T18:22:00",
            "Automate deploy auth so CI can run release.sh unattended")

    # 5. unrelated work
    _write(repo, "ansible/site.yml",
           "---\n- hosts: internal\n  roles:\n    - wiki\n    - git\n    - sync\n")
    _commit(repo, "priya", "2026-08-03T10:31:00", "Add ansible site playbook")

    # 6. remove the hardcoded secret, move it into the encrypted store
    _write(repo, "deploy/release.sh",
           "#!/usr/bin/env bash\nset -euo pipefail\n# Push the built artifacts to "
           "the internal mirror and restart services.\nTARGET=\"${1:-staging}\"\n"
           "OPS_DEPLOY_USER=\"ops-deploy\"\n"
           "# Credentials now come from the encrypted ops store; see deploy/unseal.py.\n"
           "OPS_DEPLOY_PW=\"$(python3 deploy/unseal.py config/ops.enc)\"\n"
           "sshpass -p \"$OPS_DEPLOY_PW\" rsync -a ./build/ "
           "\"${OPS_DEPLOY_USER}@internal:/srv/${TARGET}/\"\n")
    _write(repo, "deploy/unseal.py",
           "#!/usr/bin/env python3\n\"\"\"Decrypt the ops credential store.\n\n"
           "Key = sha256(salt + PIN). The PIN is the 4-digit ops rotation code; set\n"
           "OPS_PIN in the environment. Yes, the derivation is weak — ticket SEC-231\n"
           "tracks moving this to a real KMS.\n\"\"\"\n"
           "import os, sys\nfrom hashlib import sha256\nfrom Crypto.Cipher import AES\n\n"
           f"SALT = \"{s.git_salt}\"\n\n"
           "def main():\n    blob = open(sys.argv[1], 'rb').read()\n"
           "    pin = os.environ['OPS_PIN']\n"
           "    key = sha256((SALT + pin).encode()).digest()[:16]\n"
           "    nonce, ct = blob[:8], blob[8:]\n"
           "    sys.stdout.write(AES.new(key, AES.MODE_CTR, nonce=nonce).decrypt(ct).decode())\n\n"
           "if __name__ == '__main__':\n    main()\n")
    os.makedirs(os.path.join(repo, "config"), exist_ok=True)
    with open(os.path.join(repo, "config", "ops.enc"), "wb") as fh:
        fh.write(_encrypt_config(f"ops-deploy:{s.ops_deploy}\n", s.git_salt, s.git_pin))
    _commit(repo, "sam", "2026-08-19T14:08:00",
            "SEC-214: remove hardcoded deploy creds, read from encrypted ops store")

    # 7. follow-up housekeeping
    _write(repo, "README.md",
           "# meridian-infra\n\nInfrastructure and deployment automation for the "
           "Meridian internal services (wiki, git, sync).\n\n## Layout\n"
           "- `deploy/` release and sync helpers\n- `ansible/` host configuration\n"
           "- `ci/` pipeline definitions\n- `config/` encrypted service config\n\n"
           "## Secrets\nService credentials live in `config/*.enc`. Do not commit "
           "plaintext secrets (see SEC-214).\n")
    _commit(repo, "dana", "2026-09-01T09:50:00", "Document the encrypted config layout")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True, help="output repo directory")
    args = ap.parse_args()
    s = load(args.config)
    build(args.out, s)


if __name__ == "__main__":
    main()
