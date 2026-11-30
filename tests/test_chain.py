"""End-to-end chain checks (docs/DESIGN.md §7).

Stubs: walk the eight stages against a running range and assert each flag is
reachable only via its intended path. Skipped until a range is up.
"""
import pytest

pytestmark = pytest.mark.skip(reason="requires a running range; implemented in build phase")


def test_stage1_sqli_grants_agent(hosts):
    raise NotImplementedError


def test_web_flag_only_via_admin_panel(hosts):
    # Web flag must NOT be extractable via the Stage 1 injection (F1).
    raise NotImplementedError


def test_shell_on_dmz_via_polyglot(hosts):
    raise NotImplementedError


def test_pivot_requires_pcap_creds(hosts):
    raise NotImplementedError


def test_vault_requires_ops_deploy_first(hosts):
    # Stage 7 unreachable until Stage 6 yields ops-deploy (F4).
    raise NotImplementedError


def test_root_only_via_path_hijack(hosts):
    raise NotImplementedError
