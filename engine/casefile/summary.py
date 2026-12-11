"""Plain one-line factual summaries of clues (used by the walkthrough and as fallback text)."""

from __future__ import annotations

from .case import Case


def short_name(case: Case, sid: int) -> str:
    return case.suspects[sid].name


def room(case: Case, rid: int) -> str:
    return case.map.rooms[rid].name


def at(case: Case, slot: int) -> str:
    return case.slots[slot].label


def summarize(clue, case: Case) -> str:
    k = clue.kind
    if k == "sighting":
        return (
            f"{short_name(case, clue.suspect)} was in the {room(case, clue.room)} "
            f"at {at(case, clue.slot)}."
        )
    if k == "together":
        return (
            f"{short_name(case, clue.a)} and {short_name(case, clue.b)} were in the same room "
            f"at {at(case, clue.slot)}."
        )
    if k == "absence":
        return (
            f"{short_name(case, clue.suspect)} was not in the {room(case, clue.room)} "
            f"at {at(case, clue.slot)}."
        )
    if k == "weapon_location":
        return f"The {case.weapons[clue.weapon].name} was kept in the {room(case, clue.room)}."
    if k == "time_of_death":
        if clue.earliest == clue.latest:
            return f"The murder happened at {at(case, clue.earliest)}."
        return f"The murder happened between {at(case, clue.earliest)} and {at(case, clue.latest)}."
    if k == "handedness":
        return f"The killer is {clue.hand}-handed."
    if k == "shoe_size":
        return f"The killer wears shoe size {clue.size}."
    if k == "height":
        return f"The killer is between {clue.min_cm} and {clue.max_cm} cm tall."
    if k == "alibi_location":
        return (
            f"{short_name(case, clue.suspect)} claims to have been in the "
            f"{room(case, clue.room)} at {at(case, clue.slot)}."
        )
    if k == "alibi_companion":
        return (
            f"{short_name(case, clue.suspect)} claims to have been with "
            f"{short_name(case, clue.other)} at {at(case, clue.slot)}."
        )
    raise ValueError(f"unknown clue kind {k}")
