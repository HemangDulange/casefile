import random

import pytest
from helpers import tiny_case, tiny_truth
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from casefile import GENERATOR_VERSION
from casefile.case import Case
from casefile.cluegen import clue_pool
from casefile.clues import (
    AbsenceClue,
    AlibiCompanionClue,
    AlibiLocationClue,
    HandednessClue,
    HeightClue,
    ShoeSizeClue,
    SightingClue,
    TimeOfDeathClue,
    TogetherClue,
    WeaponLocationClue,
)
from casefile.model import Answer
from casefile.solver import (
    ClueSetChecker,
    count_solutions,
    find_solution,
    is_consistent,
    is_unique,
    is_valid,
    solutions,
    truth_is_solution,
)
from casefile.world import case_from_world, generate_world

BASIL_IN_HALL = [SightingClue(suspect=1, room=0, slot=t, source="camera") for t in range(8)]
KNIFE_IN_STUDY = WeaponLocationClue(weapon=0, room=2)


def full_pool_case(seed: int) -> Case:
    case = case_from_world(generate_world(seed), GENERATOR_VERSION)
    return case.with_clues(clue_pool(case, random.Random(seed)))


# --- hand-built tiny cases -------------------------------------------------------------------


def test_no_clues_is_ambiguous():
    case = tiny_case()
    assert is_consistent(case)
    # Ada or Basil (Cora has no motive) x Knife or Rope
    assert count_solutions(case, limit=10) == 4
    assert not is_unique(case)


def test_known_unique_answer():
    case = tiny_case([*BASIL_IN_HALL, KNIFE_IN_STUDY], truth=tiny_truth())
    assert is_unique(case)
    assert solutions(case) == [Answer(culprit=0, weapon=0)]
    sol = find_solution(case)
    assert sol is not None and sol.culprit == 0 and sol.weapon == 0
    assert sol.weapon_rooms[0] == 2
    assert truth_is_solution(case)
    assert is_valid(case)


def test_known_ambiguous_culprit():
    case = tiny_case([KNIFE_IN_STUDY])
    answers = solutions(case)
    assert {a.culprit for a in answers} == {0, 1}
    assert {a.weapon for a in answers} == {0}
    assert not is_unique(case)


def test_known_ambiguous_weapon():
    case = tiny_case(BASIL_IN_HALL)
    assert {(a.culprit, a.weapon) for a in solutions(case)} == {(0, 0), (0, 1)}


def test_weapon_by_elimination():
    # Rope kept in the Hall -> by distinctness, only the Knife can be in the Study
    case = tiny_case([*BASIL_IN_HALL, WeaponLocationClue(weapon=1, room=0)])
    assert solutions(case) == [Answer(culprit=0, weapon=0)]


def test_alibi_lie_identifies_culprit():
    # Basil claims he was in the Hall at 21:30 but the camera puts him in the Study.
    clues = [
        AlibiLocationClue(suspect=1, room=0, slot=3),
        SightingClue(suspect=1, room=2, slot=3, source="camera"),
        KNIFE_IN_STUDY,
    ]
    case = tiny_case(clues)
    assert solutions(case) == [Answer(culprit=1, weapon=0)]


def test_true_alibi_is_not_a_confession():
    clues = [
        AlibiLocationClue(suspect=1, room=0, slot=3),
        SightingClue(suspect=1, room=0, slot=3, source="camera"),
        KNIFE_IN_STUDY,
    ]
    assert {a.culprit for a in solutions(tiny_case(clues))} == {0, 1}


def test_innocent_statement_is_hard_constraint():
    # Cora has no motive so can never be the culprit: her false claim is a contradiction.
    clues = [
        AlibiLocationClue(suspect=2, room=0, slot=4),
        SightingClue(suspect=2, room=1, slot=4, source="witness", witness="Hobbs"),
    ]
    assert not is_consistent(tiny_case(clues))


def test_companion_claim():
    # Basil says he was with Cora at every slot, Cora was in the Library all night.
    clues = [AlibiCompanionClue(suspect=1, other=2, slot=t) for t in range(8)]
    clues += [SightingClue(suspect=2, room=1, slot=t) for t in range(8)]
    clues += [KNIFE_IN_STUDY]
    case = tiny_case(clues)
    # if Basil is innocent he was always in the Library -> never in the Study -> Ada did it;
    # Basil being the culprit (lying) is still possible.
    assert {a.culprit for a in solutions(case)} == {0, 1}
    # a hard sighting of Basil with Cora at the murder time rules Basil out
    clues2 = clues + [TimeOfDeathClue(earliest=3, latest=3), TogetherClue(a=1, b=2, slot=3)]
    assert solutions(tiny_case(clues2)) == [Answer(culprit=0, weapon=0)]


def test_forensic_filters():
    assert {a.culprit for a in solutions(tiny_case([HandednessClue(hand="left")]))} == {0}
    assert {a.culprit for a in solutions(tiny_case([ShoeSizeClue(size=44)]))} == {1}
    assert {a.culprit for a in solutions(tiny_case([HeightClue(min_cm=165, max_cm=175)]))} == {0}
    # Cora matches the shoe print but has no motive -> no solution
    assert not is_consistent(tiny_case([ShoeSizeClue(size=37)]))


def test_contradicting_clues_unsat():
    clues = [
        SightingClue(suspect=1, room=0, slot=1),
        AbsenceClue(suspect=1, room=0, slot=1),
    ]
    case = tiny_case(clues)
    assert not is_consistent(case)
    assert find_solution(case) is None
    assert not is_unique(case)
    assert count_solutions(case) == 0


def test_teleport_is_unsat():
    clues = [SightingClue(suspect=0, room=0, slot=0), SightingClue(suspect=0, room=2, slot=1)]
    assert not is_consistent(tiny_case(clues))


def test_two_people_alone_is_unsat():
    # both motive suspects pinned in the Study at the only possible murder time
    clues = [
        TimeOfDeathClue(earliest=5, latest=5),
        SightingClue(suspect=0, room=2, slot=5),
        SightingClue(suspect=1, room=2, slot=5),
    ]
    assert not is_consistent(tiny_case(clues))


def test_weapon_rooms_distinct():
    clues = [WeaponLocationClue(weapon=0, room=1), WeaponLocationClue(weapon=1, room=1)]
    assert not is_consistent(tiny_case(clues))


def test_truth_check_detects_false_clue():
    case = tiny_case([SightingClue(suspect=1, room=1, slot=0)], truth=tiny_truth())
    assert not truth_is_solution(case)
    with pytest.raises(ValueError):
        truth_is_solution(tiny_case())


def test_holds_matches_python():
    truth = tiny_truth()
    sus = tiny_case().suspects
    assert SightingClue(suspect=0, room=2, slot=3).holds(truth, sus)
    assert not SightingClue(suspect=0, room=1, slot=3).holds(truth, sus)
    assert TogetherClue(a=0, b=1, slot=0).holds(truth, sus)
    assert AbsenceClue(suspect=2, room=0, slot=0).holds(truth, sus)
    assert TimeOfDeathClue(earliest=2, latest=4).holds(truth, sus)
    assert HandednessClue(hand="left").holds(truth, sus)
    assert not ShoeSizeClue(size=44).holds(truth, sus)
    # culprit lying still "holds"; an innocent lying does not
    assert AlibiLocationClue(suspect=0, room=0, slot=3).holds(truth, sus)
    assert not AlibiLocationClue(suspect=1, room=2, slot=3).holds(truth, sus)


def test_clue_set_checker():
    pool = [*BASIL_IN_HALL, KNIFE_IN_STUDY, HandednessClue(hand="left")]
    case = tiny_case(truth=tiny_truth())
    chk = ClueSetChecker(case, pool)
    assert not chk.unique_with([])
    assert chk.unique_with(list(range(len(pool))))
    assert chk.unique_with([9, 8])  # knife + left-handed
    assert not chk.unique_with([8])


def test_json_roundtrip_keeps_clue_types():
    case = full_pool_case(3)
    again = Case.model_validate_json(case.model_dump_json())
    assert again == case
    assert {type(c) for c in again.clues} == {type(c) for c in case.clues}


# --- generated-world properties --------------------------------------------------------------

SEEDS = st.integers(min_value=0, max_value=2**32 - 1)


@settings(max_examples=1000, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(seed=SEEDS)
def test_truth_is_always_a_solution(seed):
    case = full_pool_case(seed)
    for clue in case.clues:
        assert clue.holds(case.truth, case.suspects), clue
    assert truth_is_solution(case)


@settings(max_examples=40, deadline=None)
@given(seed=SEEDS)
def test_each_generated_clue_satisfiable_and_full_pool_unique(seed):
    case = full_pool_case(seed)
    for clue in case.clues[::7]:
        assert is_consistent(case.with_clues([clue]))
    assert is_unique(case)
    assert solutions(case) == [Answer(culprit=case.truth.culprit, weapon=case.truth.weapon)]
