"""Seeded ground-truth world generator.

Everything here is driven by a single `random.Random(seed)` instance, so the same seed always
produces the identical world.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from . import names
from .case import Case
from .model import (
    N_SLOTS,
    Frozen,
    GroundTruth,
    Map,
    Room,
    Suspect,
    Victim,
    Weapon,
)

STAY_PROBABILITY = 0.4


@dataclass(frozen=True)
class WorldConfig:
    rooms: tuple[int, int] = (6, 10)
    suspects: tuple[int, int] = (4, 8)
    weapons: tuple[int, int] = (3, 5)

    def __post_init__(self) -> None:
        for lo, hi in (self.rooms, self.suspects, self.weapons):
            if lo > hi:
                raise ValueError("range low > high")
        if self.rooms[0] < 3 or self.suspects[0] < 2 or self.weapons[0] < 1:
            raise ValueError("world too small")
        if self.weapons[1] > self.rooms[0]:
            raise ValueError("need at least one room per weapon")


class World(Frozen):
    seed: int
    setting: str
    map: Map
    suspects: list[Suspect]
    weapons: list[Weapon]
    victim: Victim
    truth: GroundTruth

    @property
    def body_room(self) -> int:
        return self.truth.murder_room


def generate_map(rng: random.Random, n_rooms: int) -> Map:
    room_names = rng.sample(names.ROOM_NAMES, n_rooms)
    rooms = [Room(id=i, name=n) for i, n in enumerate(room_names)]
    order = list(range(n_rooms))
    rng.shuffle(order)
    edges: set[tuple[int, int]] = set()
    # random spanning tree guarantees connectivity
    for i in range(1, n_rooms):
        a = order[i]
        b = order[rng.randrange(i)]
        edges.add((min(a, b), max(a, b)))
    # a few extra corridors to create loops
    extra = rng.randint(1, max(1, n_rooms // 2))
    candidates = [
        (a, b) for a in range(n_rooms) for b in range(a + 1, n_rooms) if (a, b) not in edges
    ]
    rng.shuffle(candidates)
    edges.update(candidates[:extra])
    return Map(rooms=rooms, edges=sorted(edges))


def _make_people(
    rng: random.Random, n_suspects: int
) -> tuple[list[tuple[str, str]], tuple[str, str]]:
    pairs = [(f, last) for f in names.FIRST_NAMES for last in names.LAST_NAMES]
    chosen = rng.sample(pairs, n_suspects + 1)
    # surnames must be distinct so the narrative can say "Mr. Stroud" unambiguously
    while len({last for _, last in chosen}) < len(chosen):
        chosen = rng.sample(pairs, n_suspects + 1)
    # first names must be distinct too (two "Horace"s in one case is confusing). Fixed up
    # deterministically, without consuming RNG, so the rest of the world is unaffected.
    used: set[str] = set()
    pool = names.FIRST_NAMES
    for i, (first, last) in enumerate(chosen):
        if first in used:
            start = pool.index(first)
            first = next(
                pool[(start + k) % len(pool)]
                for k in range(1, len(pool))
                if pool[(start + k) % len(pool)] not in used
            )
            chosen[i] = (first, last)
        used.add(first)
    full = [f"{f} {last}" for f, last in chosen]
    occupations = rng.sample(names.OCCUPATIONS, n_suspects + 1)
    people = list(zip(full[:n_suspects], occupations[:n_suspects], strict=True))
    victim = (full[-1], occupations[-1])
    return people, victim


def _pick(rng: random.Random, current: int | None, options: list[int]) -> int:
    """Prefer staying put (if allowed) to make timelines feel natural."""
    if current is not None and current in options and rng.random() < STAY_PROBABILITY:
        return current
    return rng.choice(options)


def _walk(
    rng: random.Random,
    game_map: Map,
    *,
    must_be: tuple[int, int] | None = None,
    must_not_be: tuple[int, int] | None = None,
) -> list[int]:
    """Random walk over N_SLOTS slots with an optional (room, slot) visit/avoid constraint."""
    moves = game_map.moves()
    all_rooms = [r.id for r in game_map.rooms]
    dist = game_map.distances_from(must_be[0]) if must_be else None
    path: list[int] = []
    for t in range(N_SLOTS):
        options = sorted(moves[path[-1]]) if path else list(all_rooms)
        if must_be is not None and dist is not None and t <= must_be[1]:
            remaining = must_be[1] - t
            options = [r for r in options if dist[r] <= remaining]
        if must_not_be is not None and t == must_not_be[1]:
            options = [r for r in options if r != must_not_be[0]]
        path.append(_pick(rng, path[-1] if path else None, options))
    return path


def generate_world(seed: int, config: WorldConfig | None = None) -> World:
    cfg = config or WorldConfig()
    rng = random.Random(seed)

    setting = rng.choice(names.SETTINGS)
    n_rooms = rng.randint(*cfg.rooms)
    n_suspects = rng.randint(*cfg.suspects)
    n_weapons = rng.randint(*cfg.weapons)

    game_map = generate_map(rng, n_rooms)

    people, (victim_name, victim_job) = _make_people(rng, n_suspects)
    n_motive = rng.randint(2, max(2, (n_suspects * 2) // 3))
    motive_ids = set(rng.sample(range(n_suspects), n_motive))
    motive_texts = rng.sample(names.MOTIVES, n_motive)
    suspects: list[Suspect] = []
    mi = 0
    for sid, (name, job) in enumerate(people):
        has_motive = sid in motive_ids
        suspects.append(
            Suspect(
                id=sid,
                name=name,
                occupation=job,
                height_cm=rng.randint(155, 195),
                shoe_size=rng.randint(39, 44),
                handedness="left" if rng.random() < 0.3 else "right",
                motive=has_motive,
                motive_text=motive_texts[mi] if has_motive else None,
            )
        )
        mi += int(has_motive)

    weapon_names = rng.sample(names.WEAPONS, n_weapons)
    weapons = [Weapon(id=i, name=n) for i, n in enumerate(weapon_names)]

    culprit = rng.choice(sorted(motive_ids))
    murder_room = rng.randrange(n_rooms)
    murder_slot = rng.randint(1, N_SLOTS - 2)
    murder_weapon = rng.randrange(n_weapons)

    other_rooms = [r for r in range(n_rooms) if r != murder_room]
    others = rng.sample(other_rooms, n_weapons - 1)
    weapon_rooms = []
    for w in range(n_weapons):
        weapon_rooms.append(murder_room if w == murder_weapon else others.pop())

    positions = []
    for sid in range(n_suspects):
        if sid == culprit:
            positions.append(_walk(rng, game_map, must_be=(murder_room, murder_slot)))
        else:
            positions.append(_walk(rng, game_map, must_not_be=(murder_room, murder_slot)))

    truth = GroundTruth(
        positions=positions,
        weapon_rooms=weapon_rooms,
        culprit=culprit,
        weapon=murder_weapon,
        murder_room=murder_room,
        murder_slot=murder_slot,
    )
    return World(
        seed=seed,
        setting=setting,
        map=game_map,
        suspects=suspects,
        weapons=weapons,
        victim=Victim(name=victim_name, occupation=victim_job),
        truth=truth,
    )


def rule_violations(
    game_map: Map, suspects: list[Suspect], n_weapons: int, body_room: int, truth: GroundTruth
) -> list[str]:
    """Check the world rules of SPEC §2.1 against a ground truth. Empty list = valid."""
    problems: list[str] = []
    moves = game_map.moves()
    n_rooms = len(game_map.rooms)
    if len(truth.positions) != len(suspects):
        problems.append("positions/suspect count mismatch")
    for sid, path in enumerate(truth.positions):
        if len(path) != N_SLOTS:
            problems.append(f"suspect {sid}: wrong timeline length")
            continue
        if any(not 0 <= r < n_rooms for r in path):
            problems.append(f"suspect {sid}: room out of range")
            continue
        for t in range(N_SLOTS - 1):
            if path[t + 1] not in moves[path[t]]:
                problems.append(f"suspect {sid}: illegal move at slot {t}")
    if not 0 <= truth.culprit < len(suspects):
        return problems + ["culprit out of range"]
    if not suspects[truth.culprit].motive:
        problems.append("culprit has no motive")
    if truth.murder_room != body_room:
        problems.append("murder room is not the body room")
    in_room = [
        sid
        for sid, path in enumerate(truth.positions)
        if len(path) == N_SLOTS and path[truth.murder_slot] == truth.murder_room
    ]
    if in_room != [truth.culprit]:
        problems.append(f"culprit not alone with victim (present: {in_room})")
    if len(truth.weapon_rooms) != n_weapons:
        problems.append("weapon room count mismatch")
    if len(set(truth.weapon_rooms)) != len(truth.weapon_rooms):
        problems.append("weapon rooms not distinct")
    if not 0 <= truth.weapon < n_weapons:
        problems.append("weapon out of range")
    elif truth.weapon_rooms[truth.weapon] != truth.murder_room:
        problems.append("murder weapon not kept in the murder room")
    return problems


def world_violations(world: World) -> list[str]:
    return rule_violations(
        world.map, world.suspects, len(world.weapons), world.body_room, world.truth
    )


def case_from_world(world: World, generator_version: str) -> Case:
    """Wrap a world into a Case with no clues yet."""
    return Case(
        seed=world.seed,
        generator_version=generator_version,
        setting=world.setting,
        map=world.map,
        suspects=world.suspects,
        weapons=world.weapons,
        victim=world.victim,
        body_room=world.body_room,
        truth=world.truth,
    )
