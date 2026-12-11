"""The Case aggregate: world facts + clues (+ optional ground truth)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .clues import Clue
from .model import (
    Difficulty,
    GroundTruth,
    Map,
    Suspect,
    TimeSlot,
    Victim,
    WalkthroughStep,
    Weapon,
    all_slots,
)


class Case(BaseModel):
    """A full case. `truth` is None in the public (player) view."""

    model_config = ConfigDict(extra="forbid")

    seed: int
    generator_version: str
    title: str = ""
    setting: str
    intro: str = ""
    map: Map
    slots: list[TimeSlot] = Field(default_factory=all_slots)
    suspects: list[Suspect]
    weapons: list[Weapon]
    victim: Victim
    body_room: int
    clues: list[Clue] = Field(default_factory=list)
    truth: GroundTruth | None = None
    difficulty: Difficulty | None = None
    walkthrough: list[WalkthroughStep] = Field(default_factory=list)

    @property
    def n_slots(self) -> int:
        return len(self.slots)

    def public_view(self) -> Case:
        """Copy without anything that reveals the answer."""
        return self.model_copy(update={"truth": None, "walkthrough": []})

    def with_clues(self, clues: list) -> Case:
        """Copy with clues re-numbered 1..n in the given order."""
        numbered = [c.model_copy(update={"id": i + 1}) for i, c in enumerate(clues)]
        return self.model_copy(update={"clues": numbered})
