"""Case generator: reveal true clues until the answer is unique, then minimize."""

from __future__ import annotations

import hashlib
import random
import time
from dataclasses import dataclass

from . import GENERATOR_VERSION
from .case import Case
from .cluegen import clue_pool
from .model import Difficulty
from .narrative import apply_narrative
from .solver import ClueSetChecker
from .world import WorldConfig, case_from_world, generate_world

# Relative reveal weights per clue kind. Sightings dominate the pool by count, so they get a
# modest weight to keep the mix interesting.
KIND_WEIGHTS: dict[str, float] = {
    "sighting": 1.5,
    "together": 2.5,
    "absence": 3.0,
    "weapon_location": 2.0,
    "time_of_death": 1.5,
    "handedness": 1.0,
    "shoe_size": 1.0,
    "height": 1.0,
    "alibi_location": 3.0,
    "alibi_companion": 2.0,
}

# Order in which clues are presented in the case file.
PRESENTATION_ORDER = [
    "time_of_death",
    "handedness",
    "shoe_size",
    "height",
    "weapon_location",
    "sighting",
    "together",
    "absence",
    "alibi_location",
    "alibi_companion",
]

MAX_ATTEMPTS = 200


class GenerationError(RuntimeError):
    pass


@dataclass(frozen=True)
class GenerationStats:
    seed: int
    attempts: int
    pool_size: int
    revealed: int
    final: int
    z3_checks: int
    seconds: float


def derive_seed(seed: int, attempt: int) -> int:
    """Deterministic per-attempt seed. Attempt 0 uses the seed itself."""
    if attempt == 0:
        return seed
    digest = hashlib.sha256(f"casefile:{seed}:{attempt}".encode()).digest()
    return int.from_bytes(digest[:4], "big") & 0x7FFFFFFF


def reveal_order(pool: list, rng: random.Random) -> list[int]:
    """Weighted-random order of pool indices: pick a kind by weight, then a random clue of it."""
    groups: dict[str, list[int]] = {}
    for i, clue in enumerate(pool):
        groups.setdefault(clue.kind, []).append(i)
    for idxs in groups.values():
        rng.shuffle(idxs)
    order: list[int] = []
    kinds = sorted(groups)
    while kinds:
        weights = [KIND_WEIGHTS[k] for k in kinds]
        k = rng.choices(kinds, weights=weights)[0]
        order.append(groups[k].pop())
        if not groups[k]:
            kinds.remove(k)
    return order


def reveal_until_unique(checker: ClueSetChecker, order: list[int]) -> list[int]:
    revealed: list[int] = []
    for idx in order:
        revealed.append(idx)
        if checker.unique_with(revealed):
            return revealed
    raise GenerationError("full clue pool is not unique")


def minimize(checker: ClueSetChecker, revealed: list[int], rng: random.Random) -> list[int]:
    """Drop each clue in turn; keep the drop only if the answer stays unique.

    The result is irreducible: no single remaining clue can be removed.
    """
    keep = list(revealed)
    attempts = list(revealed)
    rng.shuffle(attempts)
    for idx in attempts:
        trial = [i for i in keep if i != idx]
        if checker.unique_with(trial):
            keep = trial
    return keep


def _presentation_key(clue) -> tuple:
    slot = getattr(clue, "slot", getattr(clue, "earliest", -1))
    who = getattr(clue, "suspect", getattr(clue, "a", getattr(clue, "weapon", -1)))
    return (PRESENTATION_ORDER.index(clue.kind), slot, who)


def build_case(seed: int, config: WorldConfig | None = None) -> tuple[Case, GenerationStats]:
    """One generation attempt with exactly this seed (no difficulty targeting)."""
    from .human_solver import rate_case  # local import: human_solver imports Case

    start = time.perf_counter()
    rng = random.Random(seed)
    world = generate_world(seed, config)
    case = case_from_world(world, GENERATOR_VERSION)
    pool = clue_pool(case, rng)
    checker = ClueSetChecker(case, pool)
    revealed = reveal_until_unique(checker, reveal_order(pool, rng))
    kept = minimize(checker, revealed, rng)
    clues = sorted((pool[i] for i in kept), key=_presentation_key)
    case = case.with_clues(clues)
    rating = rate_case(case)
    case = case.model_copy(update={"difficulty": rating.difficulty, "walkthrough": rating.steps})
    case = apply_narrative(case)
    stats = GenerationStats(
        seed=seed,
        attempts=1,
        pool_size=len(pool),
        revealed=len(revealed),
        final=len(kept),
        z3_checks=checker.checks,
        seconds=time.perf_counter() - start,
    )
    return case, stats


def generate_case_with_stats(
    seed: int,
    difficulty_target: Difficulty | None = None,
    config: WorldConfig | None = None,
    max_attempts: int = MAX_ATTEMPTS,
) -> tuple[Case, GenerationStats]:
    """Deterministically retry derived seeds until the human solver finishes the case
    (so the walkthrough is complete) and, if requested, the difficulty matches."""
    start = time.perf_counter()
    checks = 0
    for attempt in range(max_attempts):
        try:
            case, stats = build_case(derive_seed(seed, attempt), config)
        except GenerationError:
            continue
        checks += stats.z3_checks
        solved = bool(case.walkthrough) and case.walkthrough[-1].rule == "solved"
        if solved and (difficulty_target is None or case.difficulty == difficulty_target):
            return case, GenerationStats(
                seed=case.seed,
                attempts=attempt + 1,
                pool_size=stats.pool_size,
                revealed=stats.revealed,
                final=stats.final,
                z3_checks=checks,
                seconds=time.perf_counter() - start,
            )
    raise GenerationError(
        f"no case with difficulty={difficulty_target} after {max_attempts} attempts (seed {seed})"
    )


def generate_case(
    seed: int,
    difficulty_target: Difficulty | None = None,
    config: WorldConfig | None = None,
) -> Case:
    return generate_case_with_stats(seed, difficulty_target, config)[0]
