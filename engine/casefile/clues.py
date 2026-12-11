"""Clue types. Each clue knows how to encode itself in Z3 and how to check itself in plain Python.

`holds(truth, suspects)` takes the suspect list as well as the ground truth because forensic clues
talk about the killer's *attributes* (handedness, shoe size, height), which live on the suspects.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Literal

import z3
from pydantic import Field

from .model import N_SLOTS, Frozen, GroundTruth, Handedness, Suspect

if TYPE_CHECKING:
    from .solver import Z3Context

Slot = Annotated[int, Field(ge=0, lt=N_SLOTS)]


class BaseClue(Frozen):
    id: int = 0
    text: str = ""

    # --- interface -------------------------------------------------------------------------
    def to_z3(self, ctx: Z3Context) -> z3.BoolRef:  # pragma: no cover - abstract
        raise NotImplementedError

    def holds(self, truth: GroundTruth, suspects: list[Suspect]) -> bool:  # pragma: no cover
        raise NotImplementedError

    # suspects / slots / rooms this clue talks about (used by UI + human solver)
    def mentions_suspects(self) -> list[int]:
        return []

    def mentions_rooms(self) -> list[int]:
        return []

    def mentions_slots(self) -> list[int]:
        return []

    @property
    def is_statement(self) -> bool:
        """True for suspects' own claims (which the culprit may lie in)."""
        return False


# --- observation clues (always reliable) -----------------------------------------------------


class SightingClue(BaseClue):
    kind: Literal["sighting"] = "sighting"
    suspect: int
    room: int
    slot: Slot
    source: Literal["camera", "witness"] = "witness"
    witness: str | None = None

    def to_z3(self, ctx):
        return ctx.pos[self.suspect][self.slot] == self.room

    def holds(self, truth, suspects):
        return truth.positions[self.suspect][self.slot] == self.room

    def mentions_suspects(self):
        return [self.suspect]

    def mentions_rooms(self):
        return [self.room]

    def mentions_slots(self):
        return [self.slot]


class TogetherClue(BaseClue):
    kind: Literal["together"] = "together"
    a: int
    b: int
    slot: Slot
    witness: str | None = None

    def to_z3(self, ctx):
        return ctx.pos[self.a][self.slot] == ctx.pos[self.b][self.slot]

    def holds(self, truth, suspects):
        return truth.positions[self.a][self.slot] == truth.positions[self.b][self.slot]

    def mentions_suspects(self):
        return [self.a, self.b]

    def mentions_slots(self):
        return [self.slot]


class AbsenceClue(BaseClue):
    kind: Literal["absence"] = "absence"
    suspect: int
    room: int
    slot: Slot
    witness: str | None = None

    def to_z3(self, ctx):
        return ctx.pos[self.suspect][self.slot] != self.room

    def holds(self, truth, suspects):
        return truth.positions[self.suspect][self.slot] != self.room

    def mentions_suspects(self):
        return [self.suspect]

    def mentions_rooms(self):
        return [self.room]

    def mentions_slots(self):
        return [self.slot]


class WeaponLocationClue(BaseClue):
    kind: Literal["weapon_location"] = "weapon_location"
    weapon: int
    room: int

    def to_z3(self, ctx):
        return ctx.wroom[self.weapon] == self.room

    def holds(self, truth, suspects):
        return truth.weapon_rooms[self.weapon] == self.room

    def mentions_rooms(self):
        return [self.room]


# --- forensic clues -------------------------------------------------------------------------


class TimeOfDeathClue(BaseClue):
    kind: Literal["time_of_death"] = "time_of_death"
    earliest: Slot
    latest: Slot

    def to_z3(self, ctx):
        return z3.And(ctx.mslot >= self.earliest, ctx.mslot <= self.latest)

    def holds(self, truth, suspects):
        return self.earliest <= truth.murder_slot <= self.latest

    def mentions_slots(self):
        return list(range(self.earliest, self.latest + 1))


class _CulpritFilter(BaseClue):
    """Forensic clue that narrows the culprit by a public attribute."""

    def matches(self, suspect: Suspect) -> bool:  # pragma: no cover - abstract
        raise NotImplementedError

    def matching(self, suspects: list[Suspect]) -> list[int]:
        return [s.id for s in suspects if self.matches(s)]

    def to_z3(self, ctx):
        return ctx.culprit_in(self.matching(ctx.suspects))

    def holds(self, truth, suspects):
        return self.matches(suspects[truth.culprit])


class HandednessClue(_CulpritFilter):
    kind: Literal["handedness"] = "handedness"
    hand: Handedness

    def matches(self, suspect):
        return suspect.handedness == self.hand


class ShoeSizeClue(_CulpritFilter):
    kind: Literal["shoe_size"] = "shoe_size"
    size: int

    def matches(self, suspect):
        return suspect.shoe_size == self.size


class HeightClue(_CulpritFilter):
    kind: Literal["height"] = "height"
    min_cm: int
    max_cm: int

    def matches(self, suspect):
        return self.min_cm <= suspect.height_cm <= self.max_cm


# --- suspects' statements (culprit may lie) -------------------------------------------------


class AlibiLocationClue(BaseClue):
    kind: Literal["alibi_location"] = "alibi_location"
    suspect: int
    room: int
    slot: Slot

    @property
    def is_statement(self):
        return True

    def claim_z3(self, ctx):
        return ctx.pos[self.suspect][self.slot] == self.room

    def to_z3(self, ctx):
        # innocents never lie: the claim is binding unless the speaker is the culprit
        return z3.Implies(ctx.culprit != self.suspect, self.claim_z3(ctx))

    def claim_true(self, truth: GroundTruth) -> bool:
        return truth.positions[self.suspect][self.slot] == self.room

    def holds(self, truth, suspects):
        return truth.culprit == self.suspect or self.claim_true(truth)

    def mentions_suspects(self):
        return [self.suspect]

    def mentions_rooms(self):
        return [self.room]

    def mentions_slots(self):
        return [self.slot]


class AlibiCompanionClue(BaseClue):
    kind: Literal["alibi_companion"] = "alibi_companion"
    suspect: int
    other: int
    slot: Slot

    @property
    def is_statement(self):
        return True

    def claim_z3(self, ctx):
        return ctx.pos[self.suspect][self.slot] == ctx.pos[self.other][self.slot]

    def to_z3(self, ctx):
        return z3.Implies(ctx.culprit != self.suspect, self.claim_z3(ctx))

    def claim_true(self, truth: GroundTruth) -> bool:
        return truth.positions[self.suspect][self.slot] == truth.positions[self.other][self.slot]

    def holds(self, truth, suspects):
        return truth.culprit == self.suspect or self.claim_true(truth)

    def mentions_suspects(self):
        return [self.suspect, self.other]

    def mentions_slots(self):
        return [self.slot]


Clue = Annotated[
    SightingClue
    | TogetherClue
    | AbsenceClue
    | WeaponLocationClue
    | TimeOfDeathClue
    | HandednessClue
    | ShoeSizeClue
    | HeightClue
    | AlibiLocationClue
    | AlibiCompanionClue,
    Field(discriminator="kind"),
]

CLUE_KINDS = [
    "sighting",
    "together",
    "absence",
    "weapon_location",
    "time_of_death",
    "handedness",
    "shoe_size",
    "height",
    "alibi_location",
    "alibi_companion",
]
