from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
import time, uuid

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def foreign_keys(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")


def key():
    return db.Column(db.Integer, primary_key=True)


def ref(name):
    return db.Column(db.ForeignKey(name + ".id"))


links = db.Table(
    "movie_genres",
    db.Column("movie_id", db.ForeignKey("movies.id"), primary_key=True),
    db.Column("genre_id", db.ForeignKey("genres.id"), primary_key=True),
)


class Genre(db.Model):
    __tablename__ = "genres"
    id = key()
    name = db.Column(db.String, unique=True)


class Movie(db.Model):
    __tablename__ = "movies"
    id = db.Column(db.String, primary_key=True)
    info = db.Column(db.JSON)
    genres = db.relationship(Genre, secondary=links, lazy="selectin")
    updated = db.Column(db.Float, default=time.time)


class Session(db.Model):
    __tablename__ = "sessions"
    id = db.Column(db.String, primary_key=True, default=lambda: uuid.uuid4().hex)
    started = db.Column(db.Float, default=time.time)
    finished = db.Column(db.Float)
    mode = db.Column(db.String)
    research = db.Column(db.Boolean)
    winner = ref("movies")
    deck = db.Column(db.JSON)
    revision = db.Column(db.Integer, default=1, nullable=False)
    __mapper_args__ = {"version_id_col": revision}


class Preference(db.Model):
    __tablename__ = "preferences"
    id = db.Column(db.ForeignKey("sessions.id"), primary_key=True)
    answers = db.Column(db.JSON)


class Swipe(db.Model):
    __tablename__ = "swipes"
    id = key()
    session_id = ref("sessions")
    movie_id = ref("movies")
    liked = db.Column(db.Boolean)
    active = db.Column(db.Boolean)
    created = db.Column(db.Float, default=time.time)


class Tournament(db.Model):
    __tablename__ = "tournaments"
    id = key()
    session_id = ref("sessions")
    queue = db.Column(db.JSON)
    winner = ref("movies")


class Match(db.Model):
    __tablename__ = "tournament_matches"
    id = key()
    tournament_id = ref("tournaments")
    left = ref("movies")
    right = ref("movies")
    winner = ref("movies")
