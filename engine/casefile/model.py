"""Core domain model for Casefile (Pydantic v2)."""

from __future__ import annotations

from collections import deque
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

N_SLOTS = 8
START_MINUTE = 20 * 60
SLOT_MINUTES = 30

Handedness = Literal["left", "right"]
Difficulty = Literal["easy", "medium", "hard"]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


def slot_label(index: int) -> str:
    minutes = START_MINUTE + index * SLOT_MINUTES
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


class TimeSlot(Frozen):
    index: int = Field(ge=0, lt=N_SLOTS)
    label: str

    @classmethod
    def of(cls, index: int) -> TimeSlot:
        return cls(index=index, label=slot_label(index))


def all_slots() -> list[TimeSlot]:
    return [TimeSlot.of(i) for i in range(N_SLOTS)]


class Room(Frozen):
    id: int = Field(ge=0)
    name: str


class Map(Frozen):
    """Rooms plus an undirected adjacency graph."""

    rooms: list[Room]
    edges: list[tuple[int, int]]

    @model_validator(mode="after")
    def _check(self) -> Map:
        n = len(self.rooms)
        if [r.id for r in self.rooms] != list(range(n)):
            raise ValueError("room ids must be 0..n-1 in order")
        seen: set[tuple[int, int]] = set()
        for a, b in self.edges:
            if a == b:
                raise ValueError("self loop")
            if not (0 <= a < n and 0 <= b < n):
                raise ValueError("edge out of range")
            key = (min(a, b), max(a, b))
            if key in seen:
                raise ValueError("duplicate edge")
            seen.add(key)
        return self

    def adjacency(self) -> dict[int, frozenset[int]]:
        adj: dict[int, set[int]] = {r.id: set() for r in self.rooms}
        for a, b in self.edges:
            adj[a].add(b)
            adj[b].add(a)
        return {k: frozenset(v) for k, v in adj.items()}

    def moves(self) -> dict[int, frozenset[int]]:
        """Rooms reachable in one slot (stay put or step to a neighbour)."""
        return {r: nbrs | {r} for r, nbrs in self.adjacency().items()}

    def is_connected(self) -> bool:
        if not self.rooms:
            return True
        adj = self.adjacency()
        seen = {0}
        queue = deque([0])
        while queue:
            for nxt in adj[queue.popleft()]:
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return len(seen) == len(self.rooms)

    def distances_from(self, src: int) -> dict[int, int]:
        adj = self.adjacency()
        dist = {src: 0}
        queue = deque([src])
        while queue:
            cur = queue.popleft()
            for nxt in adj[cur]:
                if nxt not in dist:
                    dist[nxt] = dist[cur] + 1
                    queue.append(nxt)
        return dist

    def room_name(self, room_id: int) -> str:
        return self.rooms[room_id].name


class Suspect(Frozen):
    id: int = Field(ge=0)
    name: str
    occupation: str
    height_cm: int = Field(ge=140, le=210)
    shoe_size: int = Field(ge=34, le=48)
    handedness: Handedness
    motive: bool
    motive_text: str | None = None
    bio: str = ""


class Weapon(Frozen):
    id: int = Field(ge=0)
    name: str


class Victim(Frozen):
    name: str
    occupation: str


class GroundTruth(Frozen):
    positions: list[list[int]]  # [suspect][slot] -> room id
    weapon_rooms: list[int]  # [weapon] -> room id where it was kept
    culprit: int
    weapon: int
    murder_room: int
    murder_slot: int = Field(ge=0, lt=N_SLOTS)


class Answer(Frozen):
    culprit: int
    weapon: int


class WalkthroughStep(Frozen):
    index: int
    rule: str
    text: str
    split_depth: int = 0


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
    clues: list = Field(default_factory=list)  # list[Clue]; typed in casefile.clues
    truth: GroundTruth | None = None
    difficulty: Difficulty | None = None
    walkthrough: list[WalkthroughStep] = Field(default_factory=list)

    @property
    def n_slots(self) -> int:
        return len(self.slots)

    def public_view(self) -> Case:
        """Copy without anything that reveals the answer."""
        return self.model_copy(update={"truth": None, "walkthrough": []})
