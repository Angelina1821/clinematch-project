# API
GET /api/movies — source, movies.
POST /api/sessions — JSON {"mode":"deck","genre":"Drama","rating":"6","time":"b","research":"yes"}. Режим grid для сетки, время a/b/c для 90/120/150 минут. Возвращает id, rev, list, likes, round, i и результат.
GET /api/sessions/{id} — восстановление.
POST /api/sessions/{id}/{action} — передавать текущую rev. swipe принимает like (boolean), remove и select принимают movie (IMDb ID), undo отменяет последний свайп, tournament начинает заново, vote принимает movie из текущей пары. Пример {"rev":1,"like":true}. Ответ без list. 409 при старой ревизии, 400 при недопустимом действии, 422 при пустой выборке.
GET /api/statistics и /api/statistics/export — сводка и CSV исследования.
