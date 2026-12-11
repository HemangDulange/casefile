"""Build the pool of clues that are true of a ground truth (plus the culprit's lies)."""

from __future__ import annotations

import random

from . import names
from .case import Case
from .clues import (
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


def clue_pool(case: Case, rng: random.Random) -> list:
    """Every candidate clue for the generator. All of them `holds()` on the case's truth.

    Includes the culprit's false alibi statements: they "hold" in the SPEC sense because the
    culprit's statements are not binding.
    """
    truth = case.truth
    if truth is None:
        raise ValueError("clue pool needs ground truth")
    n_rooms = len(case.map.rooms)
    n_sus = len(case.suspects)
    n_slots = case.n_slots
    pos = truth.positions
    culprit = truth.culprit
    pool: list = []

    camera_rooms = set(rng.sample(range(n_rooms), rng.randint(1, 2)))
    witnesses = rng.sample(names.WITNESSES, 4)

    # sightings: camera if the room has a camera, else a staff witness
    for s in range(n_sus):
        for t in range(n_slots):
            r = pos[s][t]
            if r in camera_rooms:
                pool.append(SightingClue(suspect=s, room=r, slot=t, source="camera"))
            else:
                pool.append(
                    SightingClue(
                        suspect=s, room=r, slot=t, source="witness", witness=rng.choice(witnesses)
                    )
                )

    # together: every pair sharing a room at a slot
    for t in range(n_slots):
        for a in range(n_sus):
            for b in range(a + 1, n_sus):
                if pos[a][t] == pos[b][t]:
                    pool.append(TogetherClue(a=a, b=b, slot=t, witness=rng.choice(witnesses)))

    # absence: one random wrong room per suspect per slot
    for s in range(n_sus):
        for t in range(n_slots):
            wrong = rng.choice([r for r in range(n_rooms) if r != pos[s][t]])
            pool.append(AbsenceClue(suspect=s, room=wrong, slot=t, witness=rng.choice(witnesses)))

    # weapon locations — never the murder weapon's own room: the weapon is found by elimination
    for w, r in enumerate(truth.weapon_rooms):
        if w != truth.weapon:
            pool.append(WeaponLocationClue(weapon=w, room=r))

    # time-of-death windows of several widths
    ms = truth.murder_slot
    for width in (1, 2, 3):
        lo_min = max(0, ms - width)
        lo_max = min(ms, n_slots - 1 - width)
        if lo_min <= lo_max:
            lo = rng.randint(lo_min, lo_max)
            pool.append(TimeOfDeathClue(earliest=lo, latest=lo + width))

    # killer attributes — only clues that leave at least two motive suspects standing, so a
    # forensic report narrows the field but never names the killer on its own
    killer = case.suspects[culprit]
    candidates = [
        HandednessClue(hand=killer.handedness),
        ShoeSizeClue(size=killer.shoe_size),
    ]
    for width in (6, 10, 16):
        lo = killer.height_cm - rng.randint(0, width)
        candidates.append(HeightClue(min_cm=lo, max_cm=lo + width))
    for clue in candidates:
        if sum(case.suspects[s].motive for s in clue.matching(case.suspects)) >= 2:
            pool.append(clue)

    # statements
    for s in range(n_sus):
        slots = rng.sample(range(n_slots), 3)
        if s == culprit:
            # the classic lie: "I was elsewhere" at the murder time
            lie_room = rng.choice([r for r in range(n_rooms) if r != pos[s][ms]])
            pool.append(AlibiLocationClue(suspect=s, room=lie_room, slot=ms))
            others = [o for o in range(n_sus) if o != s]
            pool.append(AlibiCompanionClue(suspect=s, other=rng.choice(others), slot=ms))
            # and some true statements away from the murder slot
            for t in slots:
                if t != ms:
                    pool.append(AlibiLocationClue(suspect=s, room=pos[s][t], slot=t))
            continue
        for t in slots:
            pool.append(AlibiLocationClue(suspect=s, room=pos[s][t], slot=t))
        for t in range(n_slots):
            mates = [o for o in range(n_sus) if o != s and pos[o][t] == pos[s][t]]
            if mates:
                pool.append(AlibiCompanionClue(suspect=s, other=rng.choice(mates), slot=t))
    return pool
