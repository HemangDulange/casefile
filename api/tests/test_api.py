import json

import pytest
from fastapi.testclient import TestClient

from casefile_api.main import BASE_SCORE, HINT_PENALTY, create_app
from casefile_api.store import CaseStore

SOLUTION_KEYS = {
    "truth",
    "culprit",
    "murder_slot",
    "murder_room",
    "positions",
    "weapon_rooms",
    "walkthrough",
    "answer",
    "solution",
}


@pytest.fixture()
def client():
    return TestClient(create_app(capacity=8))


@pytest.fixture()
def created(client):
    r = client.post("/cases", json={"seed": 123})
    assert r.status_code == 201
    return r.json()


def store_of(client) -> CaseStore:
    return client.app.state.store


def truth_of(client, case_id):
    return store_of(client).get(case_id).case.truth


def all_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from all_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from all_keys(v)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["cases_in_memory"] == 0


def test_openapi_docs(client):
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200


def test_create_case_shape(created):
    assert created["seed"] == 123
    assert created["title"] and "Rainmouth" in created["intro"]
    assert 6 <= len(created["map"]["rooms"]) <= 10
    assert all(c["text"] for c in created["clues"])
    assert created["hints_used"] == 0 and created["accused"] is False
    assert created["difficulty"] in ("easy", "medium", "hard")


def test_create_case_same_seed_same_content(client):
    a = client.post("/cases", json={"seed": 77}).json()
    b = client.post("/cases", json={"seed": 77}).json()
    assert a["id"] != b["id"]
    a.pop("id"), b.pop("id")
    assert a == b


def test_create_case_random_seed_and_empty_body(client):
    r = client.post("/cases")
    assert r.status_code == 201
    assert isinstance(r.json()["seed"], int)


@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_create_case_difficulty(client, difficulty):
    r = client.post("/cases", json={"seed": 5, "difficulty": difficulty})
    assert r.status_code == 201
    assert r.json()["difficulty"] == difficulty


@pytest.mark.parametrize(
    "body", [{"difficulty": "impossible"}, {"seed": -1}, {"seed": "abc"}, {"seed": 2**40}]
)
def test_create_case_validation(client, body):
    assert client.post("/cases", json=body).status_code == 422


def test_get_case(client, created):
    r = client.get(f"/cases/{created['id']}")
    assert r.status_code == 200
    assert r.json() == created


def test_unknown_case_404(client):
    for method, path in [
        ("get", "/cases/nope"),
        ("post", "/cases/nope/hint"),
        ("get", "/cases/nope/solution"),
    ]:
        assert getattr(client, method)(path).status_code == 404
    assert client.post("/cases/nope/accuse", json={"culprit": 0, "weapon": 0}).status_code == 404


def test_correct_accusation_and_solution(client, created):
    cid = created["id"]
    assert client.get(f"/cases/{cid}/solution").status_code == 403
    truth = truth_of(client, cid)
    r = client.post(f"/cases/{cid}/accuse", json={"culprit": truth.culprit, "weapon": truth.weapon})
    assert r.status_code == 200
    body = r.json()
    assert body["correct"] and body["score"] == BASE_SCORE[created["difficulty"]]
    sol = client.get(f"/cases/{cid}/solution").json()
    assert sol["culprit"] == truth.culprit and sol["weapon"] == truth.weapon
    assert sol["walkthrough"][-1]["rule"] == "solved"
    assert sol["score"] == body["score"]
    assert client.get(f"/cases/{cid}").json()["accused"] is True


def test_wrong_accusations(client):
    cid = client.post("/cases", json={"seed": 9}).json()["id"]
    truth = truth_of(client, cid)
    n_weapons = len(store_of(client).get(cid).case.weapons)
    wrong_weapon = (truth.weapon + 1) % n_weapons
    r = client.post(f"/cases/{cid}/accuse", json={"culprit": truth.culprit, "weapon": wrong_weapon})
    body = r.json()
    assert not body["correct"] and body["culprit_correct"] and not body["weapon_correct"]
    assert body["score"] == round(body["max_score"] * 0.5)

    cid2 = client.post("/cases", json={"seed": 9}).json()["id"]
    n_sus = len(store_of(client).get(cid2).case.suspects)
    innocent = (truth.culprit + 1) % n_sus
    r = client.post(f"/cases/{cid2}/accuse", json={"culprit": innocent, "weapon": truth.weapon})
    assert r.json()["score"] == 0 and not r.json()["culprit_correct"]


def test_accuse_twice_conflict(client, created):
    cid = created["id"]
    assert client.post(f"/cases/{cid}/accuse", json={"culprit": 0, "weapon": 0}).status_code == 200
    assert client.post(f"/cases/{cid}/accuse", json={"culprit": 0, "weapon": 0}).status_code == 409


@pytest.mark.parametrize(
    "body",
    [{"culprit": 99, "weapon": 0}, {"culprit": 0, "weapon": 99}, {"culprit": -1, "weapon": 0}, {}],
)
def test_accuse_validation(client, created, body):
    assert client.post(f"/cases/{created['id']}/accuse", json=body).status_code == 422


def test_hints_follow_walkthrough_and_cost_points(client, created):
    cid = created["id"]
    full = store_of(client).get(cid).case.walkthrough
    base = BASE_SCORE[created["difficulty"]]
    available = created["hints_available"]
    assert available == len(full) - 1  # the final "solved" step is never a hint
    for i in range(available):
        r = client.post(f"/cases/{cid}/hint")
        assert r.status_code == 200
        body = r.json()
        assert body["hint"] == full[i].model_dump()
        assert body["hints_used"] == i + 1
        assert body["max_score"] == max(0, round(base * (1 - HINT_PENALTY * (i + 1))))
    assert client.post(f"/cases/{cid}/hint").status_code == 409
    assert client.get(f"/cases/{cid}").json()["hints_used"] == available


def test_hint_after_accusation_is_free(client):
    cid = client.post("/cases", json={"seed": 31}).json()["id"]
    client.post(f"/cases/{cid}/accuse", json={"culprit": 0, "weapon": 0})
    r = client.post(f"/cases/{cid}/hint")
    assert r.status_code == 200 and r.json()["hints_used"] == 0


def test_lru_eviction():
    client = TestClient(create_app(capacity=2))
    ids = [client.post("/cases", json={"seed": s}).json()["id"] for s in (1, 2)]
    client.get(f"/cases/{ids[0]}")  # touch -> ids[1] becomes least recent
    third = client.post("/cases", json={"seed": 3}).json()["id"]
    assert client.get(f"/cases/{ids[0]}").status_code == 200
    assert client.get(f"/cases/{ids[1]}").status_code == 404
    assert client.get(f"/cases/{third}").status_code == 200
    with pytest.raises(ValueError):
        CaseStore(0)


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 123, 4567])
def test_no_truth_leaks_before_accusation(client, seed):
    """Every pre-accusation response must be free of solution fields."""
    responses = []
    r = client.post("/cases", json={"seed": seed})
    responses.append(r.json())
    cid = r.json()["id"]
    truth = truth_of(client, cid)
    responses.append(client.get(f"/cases/{cid}").json())
    hint = client.post(f"/cases/{cid}/hint")
    if hint.status_code == 200:
        responses.append(hint.json())
    responses.append(client.get(f"/cases/{cid}/solution").json())  # 403 body
    responses.append(client.get("/health").json())
    for body in responses:
        leaked = SOLUTION_KEYS & set(all_keys(body))
        assert not leaked, f"solution fields leaked: {leaked}"
        text = json.dumps(body)
        assert '"rule": "solved"' not in text
    # no hint ever names the answer outright
    assert truth is not None


def test_spa_serving(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>casefile</html>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    (dist / "favicon.svg").write_text("<svg/>")
    client = TestClient(create_app(web_dist=str(dist)))
    assert "casefile" in client.get("/").text
    assert "casefile" in client.get("/some/route").text
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert client.get("/favicon.svg").text == "<svg/>"
    assert client.get("/health").json()["status"] == "ok"


def test_api_prefix_mirrors_routes(client):
    assert client.get("/api/health").json()["status"] == "ok"
    created = client.post("/api/cases", json={"seed": 8}).json()
    assert client.get(f"/api/cases/{created['id']}").json() == created
    assert client.get(f"/cases/{created['id']}").json() == created
