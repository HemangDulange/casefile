import json
import random

import pytest
from helpers import tiny_case, tiny_truth
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from casefile import GENERATOR_VERSION
from casefile.cli import main as cli_main
from casefile.cluegen import clue_pool
from casefile.clues import (
    AlibiLocationClue,
    SightingClue,
    TimeOfDeathClue,
    WeaponLocationClue,
)
from casefile.generator import (
    GenerationError,
    build_case,
    derive_seed,
    generate_case,
    generate_case_with_stats,
    minimize,
    reveal_order,
    reveal_until_unique,
)
from casefile.human_solver import rate_case
from casefile.solver import ClueSetChecker, is_unique, is_valid
from casefile.world import case_from_world, generate_world

SEEDS = st.integers(min_value=0, max_value=2**31 - 1)
SLOW = settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.too_slow])


def test_same_seed_same_case():
    a = generate_case(42)
    b = generate_case(42)
    assert a.model_dump_json() == b.model_dump_json()


def test_different_seed_different_case():
    assert generate_case(1).model_dump_json() != generate_case(2).model_dump_json()


def test_derive_seed():
    assert derive_seed(5, 0) == 5
    assert derive_seed(5, 1) == derive_seed(5, 1)
    assert derive_seed(5, 1) != derive_seed(5, 2)


@pytest.mark.parametrize("target", ["easy", "medium", "hard"])
def test_difficulty_target(target):
    case, stats = generate_case_with_stats(11, target)
    assert case.difficulty == target
    assert stats.attempts >= 1
    assert is_valid(case)
    assert generate_case(11, target) == case


def test_reveal_order_is_permutation():
    case = case_from_world(generate_world(3), GENERATOR_VERSION)
    pool = clue_pool(case, random.Random(3))
    order = reveal_order(pool, random.Random(9))
    assert sorted(order) == list(range(len(pool)))


def test_reveal_fails_on_non_unique_pool():
    case = tiny_case(truth=tiny_truth())
    pool = [SightingClue(suspect=2, room=1, slot=0)]
    with pytest.raises(GenerationError):
        reveal_until_unique(ClueSetChecker(case, pool), [0])


def test_minimize_tiny():
    case = tiny_case(truth=tiny_truth())
    pool = [SightingClue(suspect=1, room=0, slot=t, source="camera") for t in range(8)] + [
        WeaponLocationClue(weapon=1, room=0),
        AlibiLocationClue(suspect=1, room=0, slot=3),
    ]
    chk = ClueSetChecker(case, pool)
    full = list(range(len(pool)))
    assert chk.unique_with(full)
    kept = minimize(chk, full, random.Random(0))
    assert chk.unique_with(kept)
    for i in kept:
        assert not chk.unique_with([k for k in kept if k != i])


@SLOW
@given(seed=SEEDS)
def test_generated_case_is_valid_and_irreducible(seed):
    case, stats = build_case(seed)
    assert stats.final == len(case.clues) <= stats.revealed <= stats.pool_size
    # every clue true of the truth, truth satisfies Z3, answer unique (blocking clause)
    for clue in case.clues:
        assert clue.holds(case.truth, case.suspects)
    assert is_valid(case)
    # minimal: removing any single clue breaks uniqueness
    for i in range(len(case.clues)):
        assert not is_unique(case.with_clues(case.clues[:i] + case.clues[i + 1 :]))
    # clue ids are 1..n
    assert [c.id for c in case.clues] == list(range(1, len(case.clues) + 1))


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(seed=SEEDS)
def test_human_solver_matches_truth(seed):
    try:
        case, _ = build_case(seed)
    except GenerationError:
        return
    rating = rate_case(case)
    if rating.finished:
        assert rating.culprit == case.truth.culprit
        assert rating.weapon == case.truth.weapon
        assert rating.steps[-1].rule == "solved"
    assert [s.index for s in rating.steps] == list(range(1, len(rating.steps) + 1))
    assert rating.difficulty in ("easy", "medium", "hard")
    if rating.lie_used or rating.max_split_depth >= 2:
        assert rating.difficulty == "hard"


def test_human_solver_easy_tiny():
    clues = [SightingClue(suspect=1, room=0, slot=t) for t in range(8)]
    clues += [WeaponLocationClue(weapon=1, room=0)]
    r = rate_case(tiny_case(clues, truth=tiny_truth()).with_clues(clues))
    assert r.finished and r.difficulty == "easy"
    assert (r.culprit, r.weapon) == (0, 0)


def test_human_solver_lie_is_hard():
    clues = [
        AlibiLocationClue(suspect=1, room=0, slot=3),
        SightingClue(suspect=1, room=2, slot=3, source="camera"),
        WeaponLocationClue(weapon=1, room=0),
    ]
    r = rate_case(tiny_case().with_clues(clues))
    assert r.finished and r.lie_used and r.difficulty == "hard"
    assert r.culprit == 1
    assert any(s.rule == "lie" for s in r.steps)


def test_human_solver_movement_clears_suspect():
    # Basil is in the Hall at 21:00 and 22:30; the Study is two moves from the Hall, so he
    # cannot be there at 21:30 or 22:00 (the murder window) and still be back in time.
    clues = [
        WeaponLocationClue(weapon=1, room=0),
        SightingClue(suspect=1, room=0, slot=2),
        SightingClue(suspect=1, room=0, slot=5),
        TimeOfDeathClue(earliest=3, latest=4),
    ]
    r = rate_case(tiny_case().with_clues(clues))
    assert r.finished and r.difficulty == "easy"
    assert r.culprit == 0
    assert any(s.rule == "eliminate" for s in r.steps)


def test_cli_generate_and_verify(tmp_path, capsys):
    assert cli_main(["generate", "--seed", "4"]) == 0
    out = capsys.readouterr().out
    path = tmp_path / "case.json"
    path.write_text(out)
    assert cli_main(["verify", str(path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report == {"solutions": 1, "unique": True, "truth_consistent": True}
    assert cli_main(["generate", "--seed", "4", "--public"]) == 0
    public = json.loads(capsys.readouterr().out)
    assert public["truth"] is None and public["walkthrough"] == []
