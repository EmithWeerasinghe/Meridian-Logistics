#!/usr/bin/env bash
# Install the pinned ansible-core in-guest so Vagrant's ansible_local provisioner
# can run with install=false, and write the ansible config to a root-owned path.
#
# Why not let Vagrant install it: on Debian 12 the system Python is PEP 668
# "externally managed", so Vagrant's pip bootstrap (curl get-pip.py | python) is
# refused. We install ansible-core directly with --break-system-packages, which
# is safe here because this is a throwaway, internet-sealed build VM and the
# roles use only ansible.builtin modules (no extra collections needed).
set -euo pipefail

ver="${ANSIBLE_CORE_VERSION:-2.17.5}"

# Write the ansible config FIRST, every run (even when ansible is already
# installed) so config fixes take effect on re-provision. The repo ansible.cfg
# lives under /opt/meridian, a world-writable HGFS mount, so ansible refuses to
# read it (and with it, roles_path). This root-owned copy is honored; paths are
# absolute. stdout_callback=yaml is intentionally omitted — that callback ships
# in community.general, not ansible-core, and the roles need no collections.
echo "bootstrap-ansible: writing /etc/ansible/ansible.cfg"
mkdir -p /etc/ansible
cat > /etc/ansible/ansible.cfg <<'CFG'
[defaults]
roles_path = /opt/meridian/infra/ansible/roles
collections_path = /opt/meridian/infra/ansible/.collections
host_key_checking = False
retry_files_enabled = False

[ssh_connection]
pipelining = True
CFG

if command -v ansible-playbook >/dev/null 2>&1 \
   && ansible --version 2>/dev/null | grep -q "core ${ver}"; then
  echo "bootstrap-ansible: ansible-core ${ver} already present."
  exit 0
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends python3-pip >/dev/null

echo "bootstrap-ansible: installing ansible-core==${ver} (pip --break-system-packages)..."
python3 -m pip install --break-system-packages --quiet "ansible-core==${ver}"
ansible --version | head -1
