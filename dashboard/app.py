"""Meridian Logistics — local player dashboard.

Tracks progress through the eight stages, serves graded hints (level 1 is always
a spoiler-free nudge), and validates the three flags (web/user/root) against the
per-build seed. Runs locally on the operator workstation; it is a convenience
and scoring tool, not part of the range.

Progress model: the three flags are the authoritative, server-validated signal.
Each stage belongs to the flag group that proves it, so stage completion is
*derived* from captured flags — opening a challenge never advances progress, and
the completion experience can only unlock once all three flags have been
validated server-side. Flag values are resolved, in order: explicit
MERIDIAN_{WEB,USER,ROOT}_FLAG env vars; artifacts/out/secrets.generated.yml; or
derived from artifacts/chain.yml with the same scheme as the artifact generators.
"""
import os
import sqlite3
import threading
import time
from pathlib import Path

import yaml
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   url_for)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FLAG_STAGES = {"web": 2, "user": 5, "root": 8}
FLAG_ORDER = ["web", "user", "root"]
TOTAL_STAGES = 8

# Which captured flag proves each stage complete. Progress is derived from these,
# never from merely opening a challenge.
STAGE_GROUP = {1: "web", 2: "web", 3: "user", 4: "user", 5: "user",
               6: "root", 7: "root", 8: "root"}
# Prerequisite flag that unlocks each group (None = always available).
GROUP_UNLOCK = {"web": None, "user": "web", "root": "user"}


def load_content():
    return yaml.safe_load((HERE / "content.yml").read_text(encoding="utf-8"))["stages"]


def load_flags():
    """Return {'web':..,'user':..,'root':..} or None if not configured."""
    env = {k: os.environ.get(f"MERIDIAN_{k.upper()}_FLAG") for k in FLAG_STAGES}
    if all(env.values()):
        return env

    gen = REPO / "artifacts" / "out" / "secrets.generated.yml"
    if gen.exists():
        d = yaml.safe_load(gen.read_text(encoding="utf-8"))
        if all(f"{k}_flag" in d for k in FLAG_STAGES):
            return {k: d[f"{k}_flag"] for k in FLAG_STAGES}

    chain = REPO / "artifacts" / "chain.yml"
    if chain.exists():
        seed = str(yaml.safe_load(chain.read_text(encoding="utf-8")).get("seed", "")).strip()
        if seed and not seed.startswith("REPLACE"):
            import sys
            sys.path.insert(0, str(REPO / "artifacts"))
            from derive import Secrets
            s = Secrets(seed)
            return {"web": s.web_flag, "user": s.user_flag, "root": s.root_flag}
    return None


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("DASH_SECRET", "local-dashboard"),
        DATABASE=os.environ.get("DASH_DB", str(HERE / "instance" / "progress.db")),
    )
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    stages = load_content()
    stage_by_id = {s["id"]: s for s in stages}

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.executescript(
                "CREATE TABLE IF NOT EXISTS solved (flag TEXT PRIMARY KEY, ts TEXT);"
                "CREATE TABLE IF NOT EXISTS hints (stage INTEGER PRIMARY KEY, revealed INTEGER NOT NULL);"
            )
        return g.db

    @app.teardown_appcontext
    def _close(_exc):
        d = g.pop("db", None)
        if d is not None:
            d.close()

    # ---- progress helpers (all derived from the server-side solved table) ----
    def solved_times():
        return {r["flag"]: r["ts"] for r in db().execute("SELECT flag, ts FROM solved")}

    def solved_flags():
        return set(solved_times())

    def revealed(stage_id):
        row = db().execute("SELECT revealed FROM hints WHERE stage = ?", (stage_id,)).fetchone()
        return row["revealed"] if row else 0

    def hints_used():
        return db().execute("SELECT COALESCE(SUM(revealed), 0) AS n FROM hints").fetchone()["n"]

    def completed_ids(done):
        return {i for i, grp in STAGE_GROUP.items() if grp in done}

    def stage_status(stage_id, done):
        grp = STAGE_GROUP[stage_id]
        if grp in done:
            return "completed"
        pre = GROUP_UNLOCK[grp]
        return "available" if (pre is None or pre in done) else "locked"

    def progress_data():
        done = solved_flags()
        comp = completed_ids(done)
        current = next((s["id"] for s in stages if stage_status(s["id"], done) == "available"), None)
        return {
            "completed": len(comp),
            "total_stages": TOTAL_STAGES,
            "percent": round(len(comp) / TOTAL_STAGES * 100),
            "remaining": TOTAL_STAGES - len(comp),
            "flags": {k: (k in done) for k in FLAG_ORDER},
            "flags_done": len(done),
            "flags_total": len(FLAG_STAGES),
            "hints_used": hints_used(),
            "all_complete": done == set(FLAG_STAGES),
            "current": current,
        }

    @app.context_processor
    def _ctx():
        return {"progress": progress_data(), "flags_configured": load_flags() is not None}

    # ---- pages ----
    @app.route("/")
    def welcome():
        return render_template("welcome.html")

    @app.route("/dashboard")
    def dashboard():
        done = solved_flags()
        rows = [{**s, "status": stage_status(s["id"], done),
                 "solved": (s["flag"] in done) if s["flag"] else None,
                 "revealed": revealed(s["id"])} for s in stages]
        recent = [dict(r) for r in
                  db().execute("SELECT flag, ts FROM solved ORDER BY ts DESC LIMIT 3")]
        return render_template("dashboard.html", stages=rows, recent=recent)

    @app.route("/challenge/<int:stage_id>")
    def challenge(stage_id):
        s = stage_by_id.get(stage_id)
        if not s:
            abort(404)
        done = solved_flags()
        return render_template(
            "challenge.html", s=s, revealed=revealed(stage_id),
            status=stage_status(stage_id, done),
            solved=(s["flag"] in done if s["flag"] else None),
            prev_id=stage_id - 1 if stage_id > 1 else None,
            next_id=stage_id + 1 if stage_id < len(stages) else None,
        )

    @app.route("/challenge/<int:stage_id>/hint", methods=["POST"])
    def reveal_hint(stage_id):
        s = stage_by_id.get(stage_id)
        if not s:
            abort(404)
        cur = revealed(stage_id)
        if cur < len(s["hints"]):
            db().execute(
                "INSERT INTO hints (stage, revealed) VALUES (?, ?) "
                "ON CONFLICT(stage) DO UPDATE SET revealed = ?",
                (stage_id, cur + 1, cur + 1),
            )
            db().commit()
        return redirect(url_for("challenge", stage_id=stage_id) + "#hints")

    @app.route("/submit", methods=["POST"])
    def submit():
        try:
            stage_id = int(request.form.get("stage", "0"))
        except (TypeError, ValueError):
            abort(404)
        value = request.form.get("flag", "").strip()
        s = stage_by_id.get(stage_id)
        if not s or not s["flag"]:
            abort(404)
        flags = load_flags()
        if not flags:
            flash("Flags are not configured yet — build the range first.", "warn")
        elif value == flags[s["flag"]]:
            # PRIMARY KEY makes this idempotent: no duplicate completion records.
            db().execute(
                "INSERT OR IGNORE INTO solved (flag, ts) VALUES (?, datetime('now'))",
                (s["flag"],),
            )
            db().commit()
            if solved_flags() == set(FLAG_STAGES):
                flash("All three flags captured.", "ok")
                return redirect(url_for("complete"))
            flash(f"Correct — {s['flag']} flag captured.", "ok")
        else:
            flash("That flag is not correct.", "err")
        return redirect(url_for("challenge", stage_id=stage_id))

    @app.route("/complete")
    def complete():
        p = progress_data()
        if not p["all_complete"]:          # server-side gate — not fakeable from the client
            flash("Capture all three flags to unlock the completion summary.", "warn")
            return redirect(url_for("dashboard"))
        times = solved_times()
        return render_template("completion.html", p=p, times=times,
                               completion_date=max(times.values()))

    @app.route("/report")
    def report():
        p = progress_data()
        if not p["all_complete"]:
            flash("The assessment report unlocks once all three flags are captured.", "warn")
            return redirect(url_for("dashboard"))
        times = solved_times()
        done = set(times)
        stage_rows = [{**s, "status": stage_status(s["id"], done),
                       "at": times.get(STAGE_GROUP[s["id"]])} for s in stages]
        timeline = [{"flag": f, "stage": FLAG_STAGES[f], "at": times[f]} for f in FLAG_ORDER]
        stats = {"stages": p["completed"], "flags": p["flags_done"],
                 "hints_used": p["hints_used"],
                 "first": min(times.values()), "last": max(times.values())}
        return render_template("report.html", p=p, stages=stage_rows,
                               timeline=timeline, stats=stats)

    @app.route("/help")
    def help_page():
        return render_template("help.html")

    @app.route("/reset", methods=["GET", "POST"])
    def reset():
        if request.method == "POST":
            db().executescript("DELETE FROM solved; DELETE FROM hints;")
            db().commit()
            flash("Progress reset.", "ok")
            return redirect(url_for("dashboard"))
        return render_template("action.html", title="Reset progress",
                               body="This clears all captured flags and revealed hints.",
                               action=url_for("reset"), confirm="Reset everything")

    @app.route("/shutdown", methods=["GET", "POST"])
    def shutdown():
        if request.method == "POST":
            threading.Thread(target=lambda: (time.sleep(0.5), os._exit(0)), daemon=True).start()
            return render_template("action.html", title="Shutting down",
                                   body="The dashboard is stopping. You can close this tab.",
                                   action=None, confirm=None)
        return render_template("action.html", title="Shut down the dashboard",
                               body="This stops the local dashboard server.",
                               action=url_for("shutdown"), confirm="Shut down")

    @app.route("/coverage")
    def coverage():
        path = HERE / "coverage.yml"
        data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {"stages": []}
        return render_template("coverage.html", coverage=data.get("stages", []))

    @app.errorhandler(404)
    def _404(_):
        return render_template("action.html", title="Not found",
                               body="That page does not exist.", action=None, confirm=None), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
