from flask import Blueprint, Response, render_template, request
from statistics import median
from .models import Session, Swipe

stats = Blueprint("stats", __name__)


def records():
    for s in Session.query.filter_by(research=True):
        sw = Swipe.query.filter_by(session_id=s.id).all()
        yield [
            s.mode,
            round(s.finished - s.started, 2) if s.finished else "",
            len(sw),
            sum(x.liked for x in sw),
            s.winner or "",
        ]


@stats.get("/api/statistics/export")
def export():
    rows = [["mode", "seconds", "swipes", "likes", "winner"]] + list(records())
    return Response(
        "\ufeff" + "\r\n".join(";".join(map(str, row)) for row in rows),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=research.csv"},
    )


@stats.get("/analytics")
@stats.get("/api/statistics")
def report():
    rows = list(records())
    result = {}
    for mode in ("deck", "grid"):
        group = [r for r in rows if r[0] == mode]
        times = [r[1] for r in group if r[1] != ""]
        result[mode] = dict(
            total=len(group),
            done=len(times),
            seconds=median(times) if times else None,
            likes=sum(r[3] for r in group),
        )
    if request.path.startswith("/api"):
        return result
    return render_template("analytics.html", data=result)
