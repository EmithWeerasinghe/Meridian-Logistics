"""Anti-shortcut control checks (docs/DESIGN.md §7.5).

Stubs: each asserts a control that must hold on the built range. They are
skipped until a range is up; wire them to SSH (paramiko) in the build phase.
"""
import pytest

pytestmark = pytest.mark.skip(reason="requires a running range; implemented in build phase")


def test_vault_is_gated_to_ops_deploy(hosts):
    # F4: /opt/vault is mode 0700 owned by ops-deploy; svc-sync cannot read it.
    raise NotImplementedError


def test_no_ssh_keys_to_internal_on_dmz(hosts):
    # F3: no private keys under /home, /root, /opt/portal on meridian-dmz.
    raise NotImplementedError


def test_sudoers_grant_limited_to_svc_admin(hosts):
    # F5: only svc-admin may run meridian-maint; no privesc group memberships.
    raise NotImplementedError


def test_pcap_contains_only_svc_sync(hosts):
    # F8: the planted capture carries the svc-sync auth and nothing else.
    raise NotImplementedError


def test_defender_sensors_running(hosts):
    # Suricata and the Wazuh agents are active (DESIGN §9).
    raise NotImplementedError
