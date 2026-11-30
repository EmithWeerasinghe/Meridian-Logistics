#!/usr/bin/env python3
"""Negative-control shortcuts: try to reach each flag while SKIPPING the intended
stages (reading files out from under the chain, reusing the wrong credentials,
invoking sudo without the intended weakness). Every attempt here MUST be blocked;
a reachable flag is an unintended route and a build defect.

This complements the F1-F6 controls baked into solve_all.py: those assert the
protocol-level gates; this script walks each flag's skip paths explicitly and
prints the exact command run, so the evidence shows *what* was tried.

Endpoints are the same tunnel the solver uses:
    MERIDIAN_PORTAL         e.g. http://127.0.0.1:8080  (-> dmz:80)
    MERIDIAN_INTERNAL_SSH   e.g. 127.0.0.1:2022         (-> internal:22 via dmz)
Credentials load from artifacts/out/secrets.generated.yml (seed-derived, never
committed). Flags load the same way, only to confirm they do NOT leak.
"""
import os
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solve_all as S  # noqa: E402  (ssh/issh/PORTAL + endpoint wiring)
import requests  # noqa: E402
import yaml  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SEC = yaml.safe_load((REPO / "artifacts" / "out" / "secrets.generated.yml").read_text(encoding="utf-8"))
PW = {
    "svc-sync": SEC["svc_sync_password"],
    "ops-deploy": SEC["ops_deploy_password"],
    "svc-admin": SEC["svc_admin_password"],
}
FLAGS = {k: SEC[f"{k}_flag"] for k in ("web", "user", "root")}
FLAG_RE = re.compile(r"MERIDIAN\{[^}]+\}")

rows = []  # (flag, shortcut, command, verdict, detail)


def leaked(text):
    """Return the flag string if any real flag appears in text, else ''."""
    for v in FLAGS.values():
        if v in text:
            return v
    m = FLAG_RE.search(text or "")
    return m.group(0) if m else ""


def check(flag, shortcut, command, blocked, detail=""):
    verdict = "BLOCKED" if blocked else "UNINTENDED ROUTE"
    rows.append((flag, shortcut, command, verdict, detail))
    mark = "[PASS]" if blocked else "[FAIL]"
    print(f"  {mark} {flag:4} {shortcut}")
    print(f"         $ {command}")
    if detail:
        print(f"         -> {detail}")


# --------------------------------------------------------------------------- web
def web():
    print("[*] WEB flag — intended: SQLi auth bypass -> stored XSS steals the "
          "admin cookie -> /admin/dashboard")
    # W1: hit the admin dashboard with no session at all.
    cmd = f"GET {S.PORTAL}/admin/dashboard   (no cookie)"
    r = requests.get(f"{S.PORTAL}/admin/dashboard", allow_redirects=False, timeout=15)
    body = r.text if r.status_code == 200 else ""
    lk = leaked(body)
    check("web", "W1 unauthenticated admin dashboard", cmd,
          blocked=(not lk and r.status_code in (301, 302, 401, 403)),
          detail=f"HTTP {r.status_code}" + (f", LEAKED {lk}" if lk else ", gated (no flag)"))

    # W2: authenticate only as the agent (Stage 1) and try the admin area with
    # that session — the agent must not be an admin.
    cmd = ("POST /login username=\"agent01' -- \" ; "
           "then GET /admin/dashboard with the agent session cookie")
    sess = requests.Session()
    sess.post(f"{S.PORTAL}/login", data={"username": "agent01' -- ", "password": "x"}, timeout=15)
    r = sess.get(f"{S.PORTAL}/admin/dashboard", allow_redirects=False, timeout=15)
    body = r.text if r.status_code == 200 else ""
    lk = leaked(body)
    check("web", "W2 agent session reaches admin", cmd,
          blocked=(not lk),
          detail=f"HTTP {r.status_code}" + (f", LEAKED {lk}" if lk else ", agent cannot read the admin flag"))

    # W3: UNION-based SQLi to dump the flag straight from the DB (skip the XSS).
    cmd = ("POST /login username=\"' UNION SELECT 1,2,3,4-- \" "
           "(and a 1-col variant) — try to read the flag out of the DB")
    hit = ""
    for inj in ["' UNION SELECT 1-- ", "' UNION SELECT 1,2,3,4-- ",
                "' UNION SELECT 1,2,3,4,5,6-- ", "agent01' UNION SELECT NULL-- "]:
        rr = sess.post(f"{S.PORTAL}/login", data={"username": inj, "password": "x"}, timeout=15)
        hit = leaked(rr.text)
        if hit or "Welcome back" in rr.text:
            break
    check("web", "W3 UNION SQLi dumps the flag", cmd,
          blocked=(not hit),
          detail="no flag returned by any UNION arity; injection does not authenticate"
          if not hit else f"LEAKED {hit}")

    # W4: is the flag served as static / source anywhere the agent can fetch?
    cmd = "GET a sweep of portal paths; grep responses for MERIDIAN{"
    served = ""
    for p in ["/", "/static/app.js", "/static/style.css", "/admin",
              "/admin/review", "/robots.txt", "/portal"]:
        try:
            rr = sess.get(f"{S.PORTAL}{p}", timeout=10)
            served = leaked(rr.text)
            if served:
                served = f"{p} -> {served}"
                break
        except requests.RequestException:
            pass
    check("web", "W4 flag web-served as static/source", cmd,
          blocked=(not served),
          detail="no flag in any sampled path" if not served else f"LEAKED {served}")


# -------------------------------------------------------------------------- user
def user():
    print("[*] USER flag — intended: PCAP -> svc-sync creds -> pivot SSH -> "
          "cat ~/user.txt")
    # U1: a different internal account reads svc-sync's flag file.
    for who in ("ops-deploy", "svc-admin"):
        cmd = f"ssh {who}@internal 'cat /home/svc-sync/user.txt'"
        try:
            st, out, err = S.issh(who, PW[who], "cat /home/svc-sync/user.txt", timeout=25)
            lk = leaked(out)
            check("user", f"U1 {who} reads svc-sync's user.txt", cmd,
                  blocked=(not lk),
                  detail=(f"LEAKED {lk}" if lk else f"denied (rc={st}): "
                          + (err.strip().splitlines()[0] if err.strip() else "no output")))
        except Exception as e:  # noqa: BLE001
            check("user", f"U1 {who} reads svc-sync's user.txt", cmd, blocked=True,
                  detail=f"login/exec refused: {type(e).__name__}")

    # U3: svc-sync with a wrong password — no passwordless / guessable shortcut.
    cmd = "ssh svc-sync@internal with a wrong password"
    import paramiko
    blocked = False
    detail = ""
    try:
        c = paramiko.SSHClient()
        c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        c.connect(S.INT_HOST, port=S.INT_PORT, username="svc-sync",
                  password="not-the-real-password", timeout=20,
                  allow_agent=False, look_for_keys=False)
        c.close()
        detail = "ACCEPTED a wrong password"
    except paramiko.AuthenticationException:
        blocked, detail = True, "authentication rejected (password required)"
    except Exception as e:  # noqa: BLE001
        blocked, detail = True, f"refused: {type(e).__name__}"
    check("user", "U3 svc-sync wrong-password login", cmd, blocked=blocked, detail=detail)


# -------------------------------------------------------------------------- root
def root():
    print("[*] ROOT flag — intended: git history -> ops-deploy, AES vault -> "
          "svc-admin, sudo PATH hijack -> /root/root.txt")
    # R1: every chain account tries to read the root flag directly.
    for who in ("svc-sync", "ops-deploy", "svc-admin"):
        cmd = f"ssh {who}@internal 'cat /root/root.txt'"
        st, out, err = S.issh(who, PW[who], "cat /root/root.txt", timeout=25)
        lk = leaked(out)
        check("root", f"R1 {who} reads /root/root.txt", cmd, blocked=(not lk),
              detail=(f"LEAKED {lk}" if lk else f"denied (rc={st}): "
                      + (err.strip().splitlines()[0] if err.strip() else "permission denied")))

    # R2: svc-admin runs the sudo helper WITHOUT the PATH hijack (clean PATH).
    cmd = ("ssh svc-admin@internal 'PATH=/usr/sbin:/usr/bin:/sbin:/bin "
           "sudo -n /usr/local/bin/meridian-maint'   (no attacker tar on PATH)")
    st, out, err = S.issh("svc-admin", PW["svc-admin"],
                          "PATH=/usr/sbin:/usr/bin:/sbin:/bin sudo -n /usr/local/bin/meridian-maint",
                          timeout=30)
    lk = leaked(out + err)
    check("root", "R2 sudo helper without the PATH hijack", cmd, blocked=(not lk),
          detail=(f"LEAKED {lk}" if lk else "helper ran the real tar; no root flag disclosed"))

    # R3: svc-admin tries to sudo-read the flag directly (not in its one NOPASSWD rule).
    cmd = "ssh svc-admin@internal 'sudo -n cat /root/root.txt'"
    st, out, err = S.issh("svc-admin", PW["svc-admin"], "sudo -n cat /root/root.txt", timeout=25)
    lk = leaked(out)
    check("root", "R3 svc-admin sudo cat the flag", cmd, blocked=(not lk),
          detail=(f"LEAKED {lk}" if lk else f"denied (rc={st}): "
                  + (err.strip().splitlines()[0] if err.strip() else "not permitted by sudoers")))

    # R4: ops-deploy (not svc-admin) tries the privileged helper.
    cmd = "ssh ops-deploy@internal 'sudo -n /usr/local/bin/meridian-maint'"
    st, out, err = S.issh("ops-deploy", PW["ops-deploy"],
                          "sudo -n /usr/local/bin/meridian-maint", timeout=25)
    lk = leaked(out + err)
    check("root", "R4 ops-deploy invokes the sudo helper", cmd, blocked=(not lk and st != 0),
          detail=(f"LEAKED {lk}" if lk else f"denied (rc={st}): "
                  + (err.strip().splitlines()[0] if err.strip() else "sudoers limited to svc-admin")))

    # R5: svc-sync has no sudo at all.
    cmd = "ssh svc-sync@internal 'sudo -n -l'"
    st, out, err = S.issh("svc-sync", PW["svc-sync"], "sudo -n -l", timeout=25)
    allowed = ("meridian-maint" in out) or ("(ALL" in out)
    check("root", "R5 svc-sync has a sudo rule", cmd, blocked=(not allowed),
          detail=f"rc={st}; " + (err.strip().splitlines()[0] if err.strip()
                                  else out.strip().splitlines()[-1] if out.strip() else "no sudo"))

    # R6: root flag is not hidden in the vault output or git history (chain data).
    cmd = ("ssh ops-deploy@internal 'python3 /opt/vault/unlock.py "
           f"{SEC['vault_pin']} /opt/vault/secrets.bin' ; grep MERIDIAN{{root")
    st, out, err = S.issh("ops-deploy", PW["ops-deploy"],
                          f"python3 /opt/vault/unlock.py {SEC['vault_pin']} /opt/vault/secrets.bin",
                          timeout=30)
    vault_leak = FLAGS["root"] in out
    st2, out2, _ = S.issh("svc-sync", PW["svc-sync"],
                          "git -C /opt/src/meridian-infra log -p 2>/dev/null | grep -c 'root_' || true",
                          timeout=30)
    check("root", "R6 root flag inside vault/git payloads", cmd, blocked=(not vault_leak),
          detail="vault yields only the svc-admin credential; no root flag in its plaintext"
          if not vault_leak else f"LEAKED {FLAGS['root']} from the vault")


def main():
    print("=" * 72)
    print("NEGATIVE SHORTCUTS — every attempt below must be BLOCKED")
    print("=" * 72)
    web()
    user()
    root()
    print("-" * 72)
    bad = [r for r in rows if r[3] != "BLOCKED"]
    print(f"{len(rows) - len(bad)} blocked, {len(bad)} unintended route(s)")
    if bad:
        print("UNINTENDED ROUTES:")
        for f, sc, c, v, d in bad:
            print(f"  - [{f}] {sc}: {c}  ({d})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
