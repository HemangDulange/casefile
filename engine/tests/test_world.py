import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from casefile.model import N_SLOTS, Map, Room, TimeSlot, slot_label
from casefile.world import WorldConfig, generate_map, generate_world, world_violations

SEEDS_1K = st.integers(min_value=0, max_value=2**32 - 1)
PROP = settings(max_examples=1000, deadline=None, suppress_health_check=[HealthCheck.too_slow])


def test_slot_labels():
    assert slot_label(0) == "20:00"
    assert slot_label(7) == "23:30"
    assert TimeSlot.of(3).label == "21:30"


def test_map_validation_rejects_bad_graphs():
    rooms = [Room(id=0, name="A"), Room(id=1, name="B")]
    with pytest.raises(ValueError):
        Map(rooms=rooms, edges=[(0, 0)])
    with pytest.raises(ValueError):
        Map(rooms=rooms, edges=[(0, 1), (1, 0)])
    with pytest.raises(ValueError):
        Map(rooms=rooms, edges=[(0, 5)])
    assert not Map(rooms=rooms, edges=[]).is_connected()
    assert Map(rooms=rooms, edges=[(0, 1)]).is_connected()


def test_same_seed_same_world():
    a = generate_world(1234)
    b = generate_world(1234)
    assert a.model_dump_json() == b.model_dump_json()


def test_different_seeds_differ():
    assert generate_world(1).model_dump_json() != generate_world(2).model_dump_json()


def test_config_ranges_respected():
    cfg = WorldConfig(rooms=(7, 7), suspects=(5, 5), weapons=(4, 4))
    w = generate_world(99, cfg)
    assert len(w.map.rooms) == 7
    assert len(w.suspects) == 5
    assert len(w.weapons) == 4


def test_bad_config():
    with pytest.raises(ValueError):
        WorldConfig(rooms=(6, 3))
    with pytest.raises(ValueError):
        WorldConfig(rooms=(3, 3), weapons=(5, 5))


def test_json_roundtrip():
    w = generate_world(7)
    assert type(w).model_validate_json(w.model_dump_json()) == w


@PROP
@given(seed=SEEDS_1K)
def test_world_properties(seed):
    w = generate_world(seed)
    # same seed -> identical world
    assert generate_world(seed) == w
    # sizes per spec
    assert 6 <= len(w.map.rooms) <= 10
    assert 4 <= len(w.suspects) <= 8
    assert 3 <= len(w.weapons) <= 5
    # map always connected
    assert w.map.is_connected()
    # every timeline respects adjacency
    moves = w.map.moves()
    for path in w.truth.positions:
        assert len(path) == N_SLOTS
        for t in range(N_SLOTS - 1):
            assert path[t + 1] in moves[path[t]]
    # culprit alone with the victim at the murder time
    t = w.truth.murder_slot
    present = [s for s, p in enumerate(w.truth.positions) if p[t] == w.truth.murder_room]
    assert present == [w.truth.culprit]
    # culprit has motive, at least two motives in play
    assert w.suspects[w.truth.culprit].motive
    assert sum(s.motive for s in w.suspects) >= 2
    # all world rules hold
    assert world_violations(w) == []
    # names unique, including first names and surnames
    people = [s.name for s in w.suspects] + [w.victim.name]
    assert len({n.split()[0] for n in people}) == len(people)
    assert len({n.split()[-1] for n in people}) == len(people)


@settings(max_examples=200, deadline=None)
@given(seed=SEEDS_1K, n=st.integers(min_value=3, max_value=12))
def test_generate_map_connected(seed, n):
    import random

    m = generate_map(random.Random(seed), n)
    assert len(m.rooms) == n
    assert m.is_connected()


def test_rule_violations_detects_problems():
    w = generate_world(5)
    truth = w.truth
    # put an innocent in the murder room at the murder time
    innocent = next(i for i in range(len(w.suspects)) if i != truth.culprit)
    positions = [list(p) for p in truth.positions]
    positions[innocent][truth.murder_slot] = truth.murder_room
    bad = truth.model_copy(update={"positions": positions})
    probs = world_violations(w.model_copy(update={"truth": bad}))
    assert any("alone" in p for p in probs)
    # teleport: jump to a non-adjacent room
    moves = w.map.moves()
    positions = [list(p) for p in truth.positions]
    far = [r for r in range(len(w.map.rooms)) if r not in moves[positions[0][0]]]
    if far:
        positions[0][1] = far[0]
        bad = truth.model_copy(update={"positions": positions})
        probs = world_violations(w.model_copy(update={"truth": bad}))
        assert any("illegal move" in p for p in probs)
