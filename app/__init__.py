from flask import Flask, request, render_template, abort
from sqlalchemy.orm.exc import StaleDataError
from .models import *
from .catalog import rank, seed, sync
from .stats import stats
import threading


def create_app(test=False):
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=(
            "sqlite:///:memory:" if test else "sqlite:///cinematch.db"
        ),
        SOURCE="Локальный каталог",
    )
    db.init_app(app)
    app.register_blueprint(stats)
    with app.app_context():
        db.create_all()
        seed()
    if not test:
        threading.Thread(target=sync, args=(app,), daemon=True).start()

    @app.get("/")
    def home():
        return render_template(
            "index.html", covers=[m.info for m in Movie.query.limit(6)]
        )

    @app.get("/api/movies")
    def movies():
        return {
            "source": app.config["SOURCE"],
            "movies": [m.info for m in Movie.query.all()],
        }

    @app.post("/api/sessions")
    def create():
        f = request.json
        if (
            not isinstance(f, dict)
            or not all(isinstance(v, str) for v in f.values())
            or f.get("rating", "0") not in ["0", "6", "7", "8"]
        ):
            abort(400)
        low, high = f.get("year_from", ""), f.get("year_to", "")
        for year in (low, high):
            if year and (len(year) != 4 or not year.isascii() or not year.isdigit() or year < "1888"):
                abort(400)
        if low and high and low > high:
            abort(400)
        deck = rank([m.info for m in Movie.query.all()], f)
        if not deck:
            return {"error": "Нет совпадений. Смягчи фильтры."}, 422
        s = Session(
            deck=deck,
            mode="grid" if f.get("mode") == "grid" else "deck",
            research=f.get("research") == "yes",
        )
        db.session.add(s)
        db.session.flush()
        db.session.add(Preference(id=s.id, answers=f))
        db.session.commit()
        return state(s, True), 201

    @app.get("/api/sessions/<sid>")
    def get(sid):
        return state(db.get_or_404(Session, sid), True)

    @app.post("/api/sessions/<sid>/<action>")
    def change(sid, action):
        s = db.get_or_404(Session, sid)
        f = request.json
        if not isinstance(f, dict):
            abort(400)
        if f.get("rev") != s.revision:
            abort(409)
        sw, t = history(s)
        liked = [x.movie_id for x in sw if x.active]
        mid = f.get("movie")
        if (
            action == "swipe"
            and s.mode == "deck"
            and len(sw) < len(s.deck)
            and type(f.get("like")) == bool
        ):
            db.session.add(
                Swipe(
                    session_id=sid,
                    movie_id=s.deck[len(sw)],
                    liked=f["like"],
                    active=f["like"],
                )
            )
        elif action == "remove" and mid in liked:
            next(x for x in sw if x.movie_id == mid).active = False
        elif action == "undo" and sw:
            db.session.delete(sw[-1])
        elif action == "tournament" and len(liked) > 1:
            db.session.add(Tournament(session_id=sid, queue=liked))
        elif action == "vote" and t and len(t.queue) > 1 and mid in t.queue[:2]:
            a, b = t.queue[:2]
            db.session.add(Match(tournament_id=t.id, left=a, right=b, winner=mid))
            t.queue = t.queue[2:] + [mid]
            if len(t.queue) == 1:
                t.winner = mid
                finish(s, mid)
        elif action == "select" and mid in (liked if s.mode == "deck" else s.deck):
            finish(s, mid)
        else:
            abort(400)
        if action in ("swipe", "remove", "undo"):
            prev = last(s)
            if prev:
                prev.queue = []
        s.revision += 1
        db.session.commit()
        return state(s)

    @app.errorhandler(StaleDataError)
    def conflict(e):
        return {"error": "Обновите страницу"}, 409

    return app


def finish(s, mid):
    if not s.finished:
        s.finished = time.time()
        s.winner = mid


def last(s):
    return (
        Tournament.query.filter_by(session_id=s.id)
        .order_by(Tournament.id.desc())
        .first()
    )


def history(s):
    return Swipe.query.filter_by(session_id=s.id).order_by(Swipe.id).all(), last(s)


def state(s, full=False):
    sw, t = history(s)
    index = {mid: i for i, mid in enumerate(s.deck)}
    out = dict(
        id=s.id,
        rev=s.revision,
        i=len(sw),
        mode=s.mode,
        likes=[index[x.movie_id] for x in sw if x.active],
        total=sum(x.liked for x in sw),
        round=[index[x] for x in t.queue] if t and t.queue else None,
        winner=index.get(s.winner),
        seconds=round((s.finished or time.time()) - s.started),
        research=s.research,
    )
    if full:
        movies = {m.id: m.info for m in Movie.query.all()}
        out["list"] = [movies[x] for x in s.deck]
    return out
