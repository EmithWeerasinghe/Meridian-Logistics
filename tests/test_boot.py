"""Boot and posture checks for the Lite range.

The operator host is intentionally kept off the isolated 10.10.10.0/24 segment,
so the port scan runs from the attacker's real vantage: the DMZ foothold. Scans
execute inside the VMs over SSH (bash /dev/tcp), which also lets us assert the
pivot-only isolation of meridian-internal (control F3).

Verifies that each finished VM:
  1. has its expected 10.10.10.x address,
  2. exposes only its intended ports to the segment, AND internal is reachable
     from the DMZ but not from elsewhere (F3),
  3. keeps that posture after a reboot,
  4. cannot reach the internet.

Runs under pytest and standalone (`python test_boot.py`). Skips cleanly when
Vagrant or a running range is unavailable. The reboot check is slow (it reloads
all three VMs); set MERIDIAN_SKIP_REBOOT=1 to skip just that one.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VAGRANT_DIR = REPO / "infra" / "vagrant"

IPS = {
    "meridian-dmz": "10.10.10.10",
    "meridian-internal": "10.10.10.20",
    "meridian-defender": "10.10.10.30",
}

# Ports probed on every target, so unexpected extras (incl. the admin-only Wazuh
# API/indexer ports) are caught if ever exposed to the segment.
SCAN_PORTS = sorted({22, 80, 443, 3000, 5000, 8000, 8080, 1514, 1515, 9200, 9300, 55000})

# (source VM, target ip, label, expected-open-ports). The attacker sits on the
# DMZ; defender is used as a second, non-DMZ vantage to see the DMZ's own segment
# exposure and to prove internal is not reachable off the pivot.
SCANS = [
    ("meridian-dmz",      "10.10.10.20", "dmz->internal (pivot)",     {22, 80, 3000}),
    ("meridian-dmz",      "10.10.10.30", "dmz->defender",             {22, 1514, 1515}),
    ("meridian-defender", "10.10.10.10", "defender->dmz (exposure)",  {22, 80}),
    ("meridian-defender", "10.10.10.20", "defender->internal (F3)",   set()),
]

NET_CHECK = ("timeout 6 bash -c 'echo > /dev/tcp/1.1.1.1/443' 2>/dev/null "
             "&& echo HAVE_NET || echo NO_INTERNET")


# ---- helpers ----
def _vagrant_available():
    return shutil.which("vagrant") is not None


def _range_running():
    try:
        r = subprocess.run(["vagrant", "status", "--machine-readable"], cwd=str(VAGRANT_DIR),
                           capture_output=True, text=True, timeout=120)
        return r.stdout.count(",state,running") >= 1
    except Exception:
        return False


def _ssh(vm, cmd, timeout=120):
    return subprocess.run(["vagrant", "ssh", vm, "-c", cmd], cwd=str(VAGRANT_DIR),
                          capture_output=True, text=True, timeout=timeout)


def guest_scan(src_vm, target_ip):
    """Open TCP ports on target_ip as seen from inside src_vm (bash /dev/tcp)."""
    ports = " ".join(str(p) for p in SCAN_PORTS)
    cmd = ('for p in %s; do timeout 1 bash -c "echo > /dev/tcp/%s/$p" '
           '2>/dev/null && echo $p; done') % (ports, target_ip)
    out = _ssh(src_vm, cmd, timeout=180).stdout
    return {int(x) for x in out.split() if x.strip().isdigit()}


def vm_has_ip(vm, ip):
    out = _ssh(vm, "ip -4 -o addr show | awk '{print $4}'").stdout
    return any(line.split("/")[0] == ip for line in out.split())


def vm_no_internet(vm):
    out = _ssh(vm, NET_CHECK).stdout
    return "NO_INTERNET" in out and "HAVE_NET" not in out


def reload_all():
    subprocess.run(["vagrant", "reload", "--no-provision"], cwd=str(VAGRANT_DIR),
                   capture_output=True, text=True, timeout=1800)
    time.sleep(20)


_skip = (not _vagrant_available()) or (not _range_running())
_reason = "range not up (vagrant/VMs unavailable)"


# ---- pytest surface ----
try:
    import pytest

    pytestmark = pytest.mark.skipif(_skip, reason=_reason)

    @pytest.mark.parametrize("vm,ip", list(IPS.items()))
    def test_expected_ip(vm, ip):
        assert vm_has_ip(vm, ip)

    @pytest.mark.parametrize("src,target,label,expected", SCANS)
    def test_attacker_side_ports(src, target, label, expected):
        assert guest_scan(src, target) == expected, label

    @pytest.mark.parametrize("vm", list(IPS))
    def test_no_internet(vm):
        assert vm_no_internet(vm)

    @pytest.mark.skipif(os.environ.get("MERIDIAN_SKIP_REBOOT") == "1", reason="reboot check disabled")
    def test_services_survive_reboot():
        reload_all()
        assert _range_running()
        for src, target, label, expected in SCANS:
            assert guest_scan(src, target) == expected, "after reboot: " + label
except ImportError:
    pass


# ---- standalone ----
def _ports_block(title):
    print(f"== {title} ==")
    ok = True
    for src, target, label, expected in SCANS:
        found = guest_scan(src, target)
        good = found == expected
        ok &= good
        print(f"  {'OK ' if good else 'FAIL'} {label}: open={sorted(found)} expected={sorted(expected)}")
    return ok


def _run():
    if _skip:
        print(f"SKIP: {_reason}")
        return 0
    ok = True
    print("== expected IPs ==")
    for vm, ip in IPS.items():
        good = vm_has_ip(vm, ip); ok &= good
        print(f"  {'OK ' if good else 'FAIL'} {vm} -> {ip}")
    ok &= _ports_block("attacker-side ports (scanned in-guest)")
    print("== no internet ==")
    for vm in IPS:
        good = vm_no_internet(vm); ok &= good
        print(f"  {'OK ' if good else 'FAIL'} {vm}")
    if os.environ.get("MERIDIAN_SKIP_REBOOT") != "1":
        print("== services survive reboot (reloading all VMs) ==")
        reload_all()
        ok &= _ports_block("attacker-side ports after reboot")
    print("\nRESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_run())
