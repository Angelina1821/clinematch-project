"""CINE-17: deterministic scenarios, isolated SQLite, no production data."""

import csv, json, statistics, time
from itertools import product
from pathlib import Path
from app import create_app
from app.catalog import rank


def run():
    client = create_app(True).test_client()
    movies = client.get("/api/movies").json["movies"]
    n = len(movies)
    data = []
    for i, ((duration, year), rating, exclude) in enumerate(
        product(
            [(0, 0), (150, 0), (120, 0), (90, 0), (0, 2020)], [0, 6, 7], ["-", "Horror"]
        ),
        1,
    ):
        f = dict(
            time={0: "any", 90: "a", 120: "b", 150: "c"}[duration],
            year_from=str(year or ""),
            rating=str(rating),
            exclude=exclude,
            mood="Посмеяться",
        )
        expected = {
            m["id"]
            for m in movies
            if (not duration or int(m["runtime"].split()[0]) <= duration)
            and (not year or int(m["year"] or 0) >= year)
            and float(m.get("imdbRating") or 0) >= rating
            and exclude not in (m.get("genres") or [])
        }
        times = []
        for _ in range(21):
            start = time.perf_counter_ns()
            ids = rank(movies, f)
            times.append((time.perf_counter_ns() - start) / 1e6)
        if set(ids) != expected or len(ids) != len(expected):
            raise ValueError(f)
        data.append(
            [
                i,
                duration or "—",
                year or "—",
                rating or "—",
                exclude,
                n,
                len(ids),
                round(100 * (1 - len(ids) / n), 2),
                round(statistics.median(times), 4),
            ]
        )
    tournaments = []
    for size in range(2, 12):
        state = client.post("/api/sessions", json={}).json
        path = "/api/sessions/" + state["id"] + "/"

        def action(name, **kwargs):
            r = client.post(path + name, json=dict(rev=state["rev"], **kwargs))
            if r.status_code != 200:
                raise RuntimeError(name)
            state.update(r.json)

        for _ in range(size):
            action("swipe", like=True)
        action("tournament")
        for j in range(size - 1):
            idx = state["round"][j % 2]
            action("vote", movie=state["list"][idx]["id"])
            if len(state["round"]) != size - j - 1:
                raise ValueError(size)
        if state["winner"] != idx:
            raise ValueError(size)
        tournaments.append([size, j + 1, idx])
    out = Path(__file__).parent / "reports"
    out.mkdir(exist_ok=True)
    headers = [
        "№",
        "Минут до",
        "Год от",
        "IMDb от",
        "Исключить",
        "Было",
        "Осталось",
        "Сокращение, %",
        "Время, мс",
    ]
    for name, cols, rows in [
        ("filters", headers, data),
        (
            "tournaments",
            ["Фильмов", "Сравнений", "Индекс победителя с нуля"],
            tournaments,
        ),
    ]:
        with (out / (name + ".csv")).open(
            "w", encoding="utf-8-sig", newline=""
        ) as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerows([cols] + rows)
    med = statistics.median(r[6] for r in data)
    pct = 100 * (1 - med / n)
    hits = sum(r[7] >= 40 for r in data)
    ms = max(r[8] for r in data)
    title = f"{n} → {med:g} фильмов · сокращение на {pct:.1f}%"
    print(title, hits, ms, min(r[6] for r in data))
    table = "".join(
        "<tr>"
        + "".join(f"<td>{x}</td>" for x in r)
        + f'<td><meter min="0" max="100" value="{r[7]}"></meter></td></tr>'
        for r in data
    )
    bars = ""
    for i in range(5):
        group = data[i * 6 : i * 6 + 6]
        count = statistics.median(x[6] for x in group)
        label = [
            "Без лимита по времени и году",
            "До 150 минут",
            "До 120 минут",
            "До 90 минут",
            "С 2020 года",
        ][i]
        bars += f'<p>{label} · <b>{count:g}</b></p><div><aside style="width:{100*count/n}%"></aside></div>'
    html = f"""<!doctype html><meta charset=utf-8><title>CineMatch · CINE-17</title>
 <style>body{{font:17px/1.5 Segoe UI,Arial;margin:5% auto;padding:0 4%;max-width:970px;color:#272239}}b,h1{{color:#a82752}}section{{overflow:auto;break-before:page}}table{{font-size:13px;border-collapse:collapse;width:100%}}td,th{{padding:4px;text-align:right;border-bottom:1px solid #ddd}}aside,div{{background:#eeeaf3;height:12px;border-radius:8px}}aside{{background:#b72960}}@media print{{body{{font-size:14px}}td{{padding:2px}}*{{print-color-adjust:exact}}}}</style>
 <b>CINEMATCH　/　CINE-17　 ·　 Технический эксперимент</b>
 <h1>{title}</h1>
 Проверяли, уменьшают ли фильтры медианный размер выдачи минимум на 40% относительно полного каталога. Порог {'достигнут' if pct>=40 else 'не достигнут'} по медиане и в {hits} из 30 отдельных сценариев. Пустых выдач — {sum(x[6]==0 for x in data)}.
 <h2>Сколько фильмов осталось в каждой группе</h2>
 Медиана по шести сочетаниям минимального рейтинга (любой, 6, 7) и исключения ужасов (да или нет). Полная шкала — {n} фильмов.
 {bars}
 <h2>Проверка алгоритмов</h2>
 <p>30 из 30 выдач совпали с независимым отбором по тем же условиям. Наибольшая из медиан времени функции rank — {ms} мс. По 21 запуску на сценарий, без сети, БД и отрисовки. Время зависит от компьютера.</p>
 <p>10 из 10 турниров с 2–11 фильмами завершились за N−1 сравнений через API. Выбор стороны чередовался. Использована отдельная база в памяти.</p>
 <p><b>Границы вывода.</b> Взята фиксированная копия data/catalog.json. Настроение «Посмеяться» влияет только на порядок. Оба режима интерфейса используют один фильтр. Эксперимент не измеряет время выбора человеком, удобство или преимущество свайпов над сеткой.</p>
 <section><h2>Все 30 комбинаций</h2><table><tr>{''.join('<th>'+x+'</th>' for x in headers)}<th>Сокращение</th></tr>{table}</table><p>Прочерк означает отсутствие ограничения. Повторный запуск — python experiment.py</p></section>"""
    (out / "report.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    run()
