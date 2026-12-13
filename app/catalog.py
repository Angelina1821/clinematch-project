from urllib.request import urlopen, Request
from pathlib import Path


def catalog(page):
    suffix = f"/skip={page*50}" if page else ""
    with urlopen(
        Request(
            "https://cinemeta-catalogs.strem.io/top/catalog/movie/top"
            + suffix
            + ".json",
            headers={"User-Agent": "CineMatch/1.0"},
        ),
        timeout=6,
    ) as response:
        return [
            {
                k: m.get(k)
                for k in "id name year genres runtime imdbRating description poster".split()
            }
            for m in json.load(response)["metas"]
            if m.get("name") and m.get("id")
        ]


import json, time, re
from concurrent.futures import ThreadPoolExecutor
from .models import Movie, Genre, db


def store(rows):
    genres = {g.name: g for g in Genre.query.all()}
    existing = {m.id: m for m in Movie.query.all()}
    for row in rows:
        mid = row.get("id", "")
        if not re.fullmatch("tt[0-9]+", mid):
            continue
        m = existing.setdefault(mid, Movie(id=mid))
        m.info = row
        m.updated = time.time()
        m.genres = [
            genres.setdefault(g, Genre(name=g)) for g in set(row.get("genres") or [])
        ]
        db.session.add(m)
    db.session.commit()


def seed():
    if not Movie.query.first():
        store(
            json.loads(
                (Path(__file__).parents[1] / "data/catalog.json").read_text(
                    encoding="utf8"
                )
            )
        )


def sync(app):
    with app.app_context(), ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(catalog, i) for i in range(4)]
        rows = []
        for job in jobs:
            try:
                rows.extend(job.result())
            except Exception:
                app.logger.warning("Cinemeta page unavailable")
        if rows:
            store(rows)
            app.config["SOURCE"] = (
                f'Cinemeta · получено {len(set(x["id"] for x in rows))} · {time.strftime("%H:%M")}'
            )


MOODS = {
    "Посмеяться": ["Comedy"],
    "Расслабиться": ["Family", "Animation", "Romance"],
    "Пощекотать нервы": ["Horror", "Thriller"],
    "Поразмышлять": ["Drama", "Mystery", "Sci-Fi"],
    "Почувствовать драйв": ["Action", "Adventure"],
}
COMPANY = {
    "Вдвоём": ["Romance", "Drama"],
    "С друзьями": ["Comedy", "Action"],
    "С семьёй": ["Animation", "Family"],
}


def rank(rows, f):
    result = []
    limit = {"a": 90, "b": 120, "c": 150}.get(f.get("time"))
    low = int(f.get("year_from") or 0)
    high = int(f.get("year_to") or 9999)
    for m in rows:
        if f.get("year_from") or f.get("year_to"):
            year = str(m.get("year"))
            if not re.fullmatch(r"[0-9]{4}", year) or not low <= int(year) <= high:
                continue
        genres = set(m.get("genres") or [])
        duration = re.match(r"\d+", str(m.get("runtime")))
        try:
            rating = float(m.get("imdbRating") or 0)
        except ValueError:
            rating = 0
        if limit and (not duration or int(duration[0]) > limit):
            continue
        if rating < int(f.get("rating", 0)) or f.get("exclude") in genres:
            continue
        score = (
            5 * (f.get("genre") in genres)
            + 3 * bool(genres.intersection(MOODS.get(f.get("mood"), [])))
            + 2 * bool(genres.intersection(COMPANY.get(f.get("with"), [])))
            + rating / 10
        )
        result.append((score, m["id"]))
    return [mid for score, mid in sorted(result, key=lambda x: -x[0])]
