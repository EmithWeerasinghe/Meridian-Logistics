#!/usr/bin/env bash
# Verify the host toolchain matches the pinned versions before any build.
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck disable=SC1091
source "${root_dir}/versions.env"

fail=0

check() {
  local name="$1" want="$2" have="$3"
  if [[ "${have}" != *"${want}"* ]]; then
    echo "  [FAIL] ${name}: want ${want}, have '${have}'"
    fail=1
  else
    echo "  [ ok ] ${name} ${want}"
  fi
}

echo "Preflight: checking pinned toolchain versions"
check "packer"  "${PACKER_VERSION}"       "$(packer version 2>/dev/null | head -n1 || true)"
check "vagrant" "${VAGRANT_VERSION}"       "$(vagrant --version 2>/dev/null || true)"
# Ansible is not required on the host: each guest provisions itself with
# ansible_local (pinned to ANSIBLE_CORE_VERSION), installed in-guest during build.
echo "  [ -- ] ansible runs in-guest via ansible_local (${ANSIBLE_CORE_VERSION})"

if [[ "${fail}" -ne 0 ]]; then
  echo "Preflight failed: install the pinned versions (see versions.env)." >&2
  exit 1
fi
echo "Preflight ok."
