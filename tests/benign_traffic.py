#!/usr/bin/env python3
"""Generate ~10 minutes of benign activity to measure detection false positives.
Normal browsing, valid agent logins, benign shipment notes, benign git/ssh/sudo
on internal. None of this is an attack; any Meridian alert it raises is a false
positive to be tuned out without weakening the real detections.

    MERIDIAN_PORTAL=http://127.0.0.1:8080  MERIDIAN_INTERNAL_SSH=127.0.0.1:2022
    BENIGN_SECONDS=600
"""
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solve_all as S  # noqa: E402
import requests  # noqa: E402

AGENTS = [("agent01", "Shipp1ng-Autumn26"), ("agent02", "Transit!0ctober"),
          ("agent03", "Depot-Nair-2026")]
CODES = ["MRD-48213", "MRD-48217", "MRD-48220", "MRD-48225"]
NOTES = [
    "Confirmed pickup window with the depot, all good.",
    "Customer requested delivery before noon on Friday.",
    "Pallet count verified against the manifest.",
    "Rescheduled transit via the northern route for weather.",
    "Signed POD received, closing this shipment out.",
    "Forklift maintenance may delay the morning dock slot.",
]
UA_BROWSER = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/129.0 Safari/537.36")

VAGRANT_KEY = str(Path(__file__).resolve().parents[1] /
                  "infra/vagrant/.vagrant/machines/meridian-internal/vmware_desktop/private_key")

counts = {"browse": 0, "login": 0, "note": 0, "git": 0, "ssh": 0, "sudo": 0}


def portal_session_login():
    s = requests.Session()
    s.headers["User-Agent"] = UA_BROWSER
    u, p = random.choice(AGENTS)
    s.post(f"{S.PORTAL}/login", data={"username": u, "password": p}, timeout=10)
    counts["login"] += 1
    return s


def browse(s):
    for path in ["/", "/track", f"/portal", f"/portal/shipment/{random.choice(CODES)}"]:
        try:
            if path == "/track":
                s.post(f"{S.PORTAL}/track", data={"code": random.choice(CODES)}, timeout=10)
            else:
                s.get(f"{S.PORTAL}{path}", timeout=10)
            counts["browse"] += 1
        except requests.RequestException:
            pass


def post_note(s):
    try:
        s.post(f"{S.PORTAL}/portal/shipment/{random.choice(CODES)}/notes",
               data={"body": random.choice(NOTES)}, timeout=10)
        counts["note"] += 1
    except requests.RequestException:
        pass


def internal_benign():
    """Benign ops on internal over the mgmt SSH (vagrant): git in a scratch repo,
    a routine sudo, a normal login. Uses the vagrant key via the NAT port, so the
    source is not 10.10.10.10 and the user is not a chain account."""
    import paramiko
    # discover mgmt port lazily once
    host, port = "127.0.0.1", internal_benign.port
    try:
        c = paramiko.SSHClient()
        c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        c.connect(host, port=port, username="vagrant", key_filename=VAGRANT_KEY,
                  timeout=15, allow_agent=False, look_for_keys=False)
        cmds = [
            "mkdir -p /tmp/scratch && cd /tmp/scratch && git init -q 2>/dev/null; "
            "echo $RANDOM > f.txt && git add f.txt && "
            "git -c user.email=a@b.c -c user.name=ops commit -qm update 2>/dev/null; git log --oneline | head -1",
            "sudo -n systemctl is-active wazuh-agent 2>/dev/null || true",  # routine sudo
            "curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/ 2>/dev/null || true",  # gitea wiki
        ]
        for cmd in cmds:
            _in, out, _err = c.exec_command(cmd, timeout=20)
            out.channel.recv_exit_status()
            if "git" in cmd:
                counts["git"] += 1
            elif "sudo" in cmd:
                counts["sudo"] += 1
        counts["ssh"] += 1
        c.close()
    except Exception:  # noqa: BLE001
        pass


def main():
    dur = int(os.environ.get("BENIGN_SECONDS", "600"))
    # resolve internal mgmt port from MERIDIAN_INTERNAL_SSH is the tunnel (2022);
    # for benign we want the NAT mgmt port instead — read from vagrant ssh-config.
    internal_benign.port = int(os.environ.get("BENIGN_INTERNAL_MGMT_PORT", "2200"))
    t_end = time.time() + dur
    print(f"[benign] running for {dur}s ...", flush=True)
    sess = portal_session_login()
    while time.time() < t_end:
        r = random.random()
        if r < 0.45:
            browse(sess)
        elif r < 0.65:
            post_note(sess)
        elif r < 0.80:
            sess = portal_session_login()
        else:
            internal_benign()
        time.sleep(random.uniform(1.5, 4.0))
    print(f"[benign] done. actions: {counts}", flush=True)


if __name__ == "__main__":
    main()
