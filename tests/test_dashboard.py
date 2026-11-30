"""Tests for the player dashboard (dashboard/app.py).

Runs under pytest, and also standalone: `python test_dashboard.py`. Each test
builds its own app on a temp database with fixed demo flags, so nothing depends
on a built range. Covers routes, flag validation, progress persistence, duplicate
prevention, the three flag indicators, the eight stage cards, the hint system,
the server-validated completion experience, and that completion cannot be forced
from the client.
"""
import importlib.util
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DASH = REPO / "dashboard"
FLAGS = {"web": "MERIDIAN{web_T}", "user": "MERIDIAN{user_T}", "root": "MERIDIAN{root_T}"}


def _client(db_path):
    for k, v in FLAGS.items():
        os.environ[f"MERIDIAN_{k.upper()}_FLAG"] = v
    os.environ["DASH_DB"] = str(db_path)
    spec = importlib.util.spec_from_file_location("dash_under_test", str(DASH / "app.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dash_under_test"] = mod
    spec.loader.exec_module(mod)
    app = mod.create_app()
    app.testing = True
    return app


def _capture(client, flag_key):
    s = {"web": 2, "user": 5, "root": 8}[flag_key]
    return client.post("/submit", data={"stage": str(s), "flag": FLAGS[flag_key]},
                       follow_redirects=True)


def _tmpdb():
    return Path(tempfile.mkdtemp()) / "p.db"


def test_all_routes_render():
    c = _client(_tmpdb()).test_client()
    for path in ["/", "/dashboard", "/help", "/coverage", "/challenge/1", "/challenge/8",
                 "/reset", "/shutdown"]:
        assert c.get(path).status_code == 200, path
    assert c.get("/challenge/99").status_code == 404
    assert c.get("/nope").status_code == 404


def test_wrong_flag_rejected():
    c = _client(_tmpdb()).test_client()
    c.post("/submit", data={"stage": "2", "flag": "MERIDIAN{nope}"}, follow_redirects=True)
    assert b"0%" in c.get("/dashboard").data or b"0 / 8" in c.get("/dashboard").data


def test_correct_flag_accepted_and_progress():
    c = _client(_tmpdb()).test_client()
    _capture(c, "web")
    d = c.get("/dashboard").data
    assert b"1 / 3 flags" in d.replace(b"\n", b" ") or b">1<" in d  # flag counter advanced
    # web -> stages 1,2 complete = 25%
    assert b"25" in d


def test_progress_formula_and_indicators():
    import re
    c = _client(_tmpdb()).test_client()
    _capture(c, "web"); _capture(c, "user")       # stages 1..5 = 5/8 = 62%
    d = c.get("/dashboard").data
    txt = re.sub(b"<[^>]+>", b"", d)              # strip tags
    assert b"62%" in txt
    assert b"5 / 8 stages complete" in txt
    # three indicators: web+user captured, root open
    assert d.count(b"captured") + d.count(b"Captured") >= 2 and b"Open" in d


def test_persistence_across_restart():
    db = _tmpdb()
    _capture(_client(db).test_client(), "web")
    # new app instance, same DB file
    d = _client(db).test_client().get("/dashboard").data
    assert b"25" in d  # still 25% after "restart"


def test_duplicate_completion_prevented():
    db = _tmpdb()
    c = _client(db).test_client()
    _capture(c, "web"); _capture(c, "web"); _capture(c, "web")
    con = sqlite3.connect(db)
    n = con.execute("SELECT COUNT(*) FROM solved WHERE flag='web'").fetchone()[0]
    con.close()
    assert n == 1


def test_eight_stage_cards():
    c = _client(_tmpdb()).test_client()
    assert c.get("/dashboard").data.count(b"/challenge/") >= 8


def test_hint_system_no_spoiler_then_reveals():
    c = _client(_tmpdb()).test_client()
    assert b"No hints shown" in c.get("/challenge/2").data
    c.post("/challenge/2/hint")
    d = c.get("/challenge/2").data.decode()
    assert "Hint 1" in d and "Nudge" in d
    assert "supervisor bot" not in d  # hint 2 technique not leaked


def test_completion_fixture_unlocks_screen():
    db = _tmpdb()
    app = _client(db)
    # fixture: all three flags captured server-side
    con = sqlite3.connect(db)
    con.executescript("CREATE TABLE IF NOT EXISTS solved (flag TEXT PRIMARY KEY, ts TEXT);")
    for f in ("web", "user", "root"):
        con.execute("INSERT OR IGNORE INTO solved VALUES (?, datetime('now'))", (f,))
    con.commit(); con.close()
    c = app.test_client()
    comp = c.get("/complete")
    assert comp.status_code == 200
    assert b"Security Assessment Complete." in comp.data
    assert b"MERIDIAN \xe2\x80\x94 COMPLETE" in comp.data or b"MERIDIAN" in comp.data
    rep = c.get("/report")
    assert rep.status_code == 200 and b"Attack-chain timeline" in rep.data
    assert b"100" in c.get("/dashboard").data  # 100%


def test_completion_cannot_be_forced_from_client():
    c = _client(_tmpdb()).test_client()
    # no flags: /complete must redirect, not render the screen
    r = c.get("/complete", follow_redirects=False)
    assert r.status_code in (301, 302)
    body = c.get("/complete", follow_redirects=True).data
    assert b"Security Assessment Complete." not in body
    # a forged query/cookie cannot unlock it
    r2 = c.get("/complete?all=1&complete=true", follow_redirects=True)
    assert b"Security Assessment Complete." not in r2.data
    # partial (2 of 3) still gated
    _capture(c, "web"); _capture(c, "user")
    assert b"Security Assessment Complete." not in c.get("/complete", follow_redirects=True).data
    assert c.get("/report", follow_redirects=False).status_code in (301, 302)


def test_no_mission_word_in_ui():
    for p in list((DASH / "templates").glob("*.html")) + [DASH / "static/css/app.css", DASH / "static/js/app.js"]:
        assert "mission" not in p.read_text(encoding="utf-8").lower(), p.name


def _run():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    ok = 0
    for fn in fns:
        try:
            fn(); print("PASS", fn.__name__); ok += 1
        except Exception as exc:
            print("FAIL", fn.__name__, "-", exc)
    print(f"\n{ok}/{len(fns)} passed")
    return 0 if ok == len(fns) else 1


if __name__ == "__main__":
    sys.exit(_run())
