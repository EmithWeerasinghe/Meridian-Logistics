#!/usr/bin/env bash
# Generate the seed-derived CTF artifacts inside the build VM, writing them back
# through the /opt/meridian synced folder so each VM's Ansible run can consume
# them. Runs as a shell provisioner BEFORE ansible_local (see Vagrantfile) so the
# generated secrets.generated.yml exists when Ansible loads it as extra_vars.
#
# Why in-guest: it keeps artifact generation off the build host. The host needs
# no Python, make, scapy or pycryptodome — only VMware + Vagrant. The guests
# already have build-time internet (management NAT) and install packages here,
# exactly as the Ansible roles do.
#
# Idempotent: one per-build seed (chain.yml) and one artifact set are generated
# by the first VM to come up; later VMs find them present and reuse them, so all
# three VMs share a single consistent seed.
set -euo pipefail

art="/opt/meridian/artifacts"
out="$art/out"
stamp="$out/secrets.generated.yml"

if [ -f "$stamp" ]; then
  echo "gen-artifacts: artifacts already present ($stamp); reusing."
  exit 0
fi

echo "gen-artifacts: installing build dependencies (python3-venv, git)..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends python3-venv git >/dev/null

# Build venv lives on guest-local disk, not the synced folder: pip is faster and
# avoids running venv binaries over the shared filesystem.
venv="/tmp/meridian-build-venv"
rm -rf "$venv"
python3 -m venv "$venv"
"$venv/bin/pip" install --quiet --upgrade pip
"$venv/bin/pip" install --quiet "pyyaml==6.0.2" "pycryptodome==3.21.0" "scapy==2.5.0"
py="$venv/bin/python"

# Fallback committer identity for the generated git history; the generator sets
# its own per-commit authors, so this is only a safety net for bare `git commit`.
export GIT_AUTHOR_NAME="Meridian Ops" GIT_AUTHOR_EMAIL="ops@meridian.local"
export GIT_COMMITTER_NAME="Meridian Ops" GIT_COMMITTER_EMAIL="ops@meridian.local"

cd "$art"
if [ ! -f chain.yml ]; then
  echo "gen-artifacts: writing a fresh per-build seed to chain.yml"
  "$py" -c 'import secrets; print("seed: \"%s\"" % secrets.token_hex(16))' > chain.yml
fi

mkdir -p "$out"
echo "gen-artifacts: generating seed-derived artifacts..."
"$py" pcap/make_pcap.py         --config chain.yml --out "$out/sync.pcap"
"$py" vault/make_vault.py       --config chain.yml --out "$out/secrets.bin"
"$py" polyglot/make_polyglot.py --config chain.yml --out "$out/polyglot.gif"
"$py" git/make_repo.py          --config chain.yml --out "$out/meridian-infra"
"$py" make_flags.py             --config chain.yml --out "$out"
cp vault/unlock.py "$out/unlock.py"

echo "gen-artifacts: done. Generated into $out:"
ls -la "$out"
