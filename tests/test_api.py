import pytest
from app import create_app
from app.catalog import rank


@pytest.fixture()
def client():
    return create_app(True).test_client()


def test_filters():
    rows = [
        dict(id=str(i), genres=[g], runtime="100 min")
        for i, g in enumerate(["Drama", "Comedy", "Crime"])
    ]
    assert rank(rows, dict(mood="Посмеяться", exclude="Crime")) == ["1", "0"]
    assert not rank(rows, dict(time="a"))


@pytest.mark.parametrize("count", [2, 5, 10])
def test_play(client, count):
    state = client.post("/api/sessions", json={"research": "yes"}).json
    path = "/api/sessions/" + state["id"]
    movies = state["list"]

    def act(name, **args):
        state.update(
            client.post(path + "/" + name, json=dict(rev=state["rev"], **args)).json
        )

    act("swipe", like=False)
    assert (
        client.post(path + "/swipe", json={"rev": 1, "like": True}).status_code == 409
    )
    act("undo")
    for i in range(count):
        act("swipe", like=True)
    assert client.get(path).json["likes"] == list(range(count))
    act("tournament")
    for i in range(count - 1):
        act("vote", movie=movies[state["round"][0]]["id"])
    assert state["winner"] == state["round"][0]
    assert client.get("/api/statistics").json["deck"]["done"] == 1
    assert client.get("/analytics").status_code == 200


def test_grid(client):
    s = client.post("/api/sessions", json={"mode": "grid"}).json
    assert (
        client.post(
            "/api/sessions/" + s["id"] + "/select",
            json={"rev": 1, "movie": s["list"][0]["id"]},
        ).status_code
        == 200
    )
    assert client.get("/api/statistics").json["grid"]["total"] == 0


def test_year_filter(client):
    rows = [{"id": str(y), "year": y} for y in (1999, 2000, 2001, 2002, None)]
    assert rank(rows, {"year_from":"2000", "year_to":"2001"}) == ["2000", "2001"]
    assert rank(rows, {"year_to":"1999"}) == ["1999"]
    assert rank(rows, {"year_from":"2002"}) == ["2002"]
    assert len(rank(rows, {})) == 5
    for invalid in [{"year_from":"2020", "year_to":"2010"}, {"year_from":"abcd"}]:
        assert client.post("/api/sessions", json=invalid).status_code == 400
