"""Z3 encoding of a case and the uniqueness proof.

Variables
---------
pos[s][t]  Int  room of suspect s at slot t
culprit    Int  suspect id
weapon     Int  weapon id
mslot      Int  murder slot
wroom[w]   Int  room where weapon w was kept

World rules (SPEC §2.1) are always asserted; each clue adds `clue.to_z3(ctx)`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import z3

from .case import Case
from .model import Answer, GroundTruth, Map, Suspect

DEFAULT_TIMEOUT_MS = 30_000


class Z3Context:
    """All Z3 variables for one case plus the public facts clues need to encode themselves."""

    def __init__(
        self,
        game_map: Map,
        suspects: Sequence[Suspect],
        n_weapons: int,
        body_room: int,
        n_slots: int,
    ) -> None:
        self.map = game_map
        self.suspects = list(suspects)
        self.n_rooms = len(game_map.rooms)
        self.n_suspects = len(self.suspects)
        self.n_weapons = n_weapons
        self.n_slots = n_slots
        self.body_room = body_room
        self.pos = [
            [z3.Int(f"pos_{s}_{t}") for t in range(n_slots)] for s in range(self.n_suspects)
        ]
        self.culprit = z3.Int("culprit")
        self.weapon = z3.Int("weapon")
        self.mslot = z3.Int("mslot")
        self.wroom = [z3.Int(f"wroom_{w}") for w in range(n_weapons)]

    @classmethod
    def for_case(cls, case: Case) -> Z3Context:
        return cls(case.map, case.suspects, len(case.weapons), case.body_room, case.n_slots)

    def culprit_in(self, ids: Sequence[int]) -> z3.BoolRef:
        if not ids:
            return z3.BoolVal(False)
        return z3.Or([self.culprit == i for i in ids])

    def rules(self) -> list[z3.BoolRef]:
        """World rules that every case obeys."""
        cs: list[z3.BoolRef] = []
        moves = self.map.moves()
        for s in range(self.n_suspects):
            for t in range(self.n_slots):
                cs.append(z3.And(self.pos[s][t] >= 0, self.pos[s][t] < self.n_rooms))
            for t in range(self.n_slots - 1):
                for r in range(self.n_rooms):
                    cs.append(
                        z3.Implies(
                            self.pos[s][t] == r,
                            z3.Or([self.pos[s][t + 1] == x for x in sorted(moves[r])]),
                        )
                    )
        cs.append(z3.And(self.culprit >= 0, self.culprit < self.n_suspects))
        cs.append(z3.And(self.weapon >= 0, self.weapon < self.n_weapons))
        cs.append(z3.And(self.mslot >= 0, self.mslot < self.n_slots))
        # culprit has a motive
        cs.append(self.culprit_in([s.id for s in self.suspects if s.motive]))
        # at the murder slot, the set of suspects in the body room is exactly {culprit}
        for t in range(self.n_slots):
            cs.append(
                z3.Implies(
                    self.mslot == t,
                    z3.And(
                        [
                            (self.pos[s][t] == self.body_room) == (self.culprit == s)
                            for s in range(self.n_suspects)
                        ]
                    ),
                )
            )
        # weapons kept in distinct rooms; the murder weapon is the one in the body room
        for w in range(self.n_weapons):
            cs.append(z3.And(self.wroom[w] >= 0, self.wroom[w] < self.n_rooms))
            cs.append(z3.Implies(self.weapon == w, self.wroom[w] == self.body_room))
        if self.n_weapons > 1:
            cs.append(z3.Distinct(self.wroom))
        return cs

    def truth_equalities(self, truth: GroundTruth) -> list[z3.BoolRef]:
        cs = [
            self.culprit == truth.culprit,
            self.weapon == truth.weapon,
            self.mslot == truth.murder_slot,
        ]
        for s, path in enumerate(truth.positions):
            cs.extend(self.pos[s][t] == r for t, r in enumerate(path))
        cs.extend(self.wroom[w] == r for w, r in enumerate(truth.weapon_rooms))
        return cs

    def answer_is(self, answer: Answer) -> z3.BoolRef:
        return z3.And(self.culprit == answer.culprit, self.weapon == answer.weapon)


@dataclass(frozen=True)
class Solution:
    culprit: int
    weapon: int
    murder_slot: int
    positions: list[list[int]]
    weapon_rooms: list[int]

    @property
    def answer(self) -> Answer:
        return Answer(culprit=self.culprit, weapon=self.weapon)


def build_solver(case: Case, clues: Sequence | None = None) -> tuple[z3.Solver, Z3Context]:
    ctx = Z3Context.for_case(case)
    solver = z3.Solver()
    solver.set("timeout", DEFAULT_TIMEOUT_MS)
    solver.add(ctx.rules())
    for clue in case.clues if clues is None else clues:
        solver.add(clue.to_z3(ctx))
    return solver, ctx


def _check(solver: z3.Solver, *assumptions) -> z3.CheckSatResult:
    result = solver.check(*assumptions)
    if result == z3.unknown:
        raise RuntimeError(f"Z3 returned unknown: {solver.reason_unknown()}")
    return result


def _extract(model: z3.ModelRef, ctx: Z3Context) -> Solution:
    def val(v):
        return model.eval(v, model_completion=True).as_long()

    return Solution(
        culprit=val(ctx.culprit),
        weapon=val(ctx.weapon),
        murder_slot=val(ctx.mslot),
        positions=[[val(v) for v in row] for row in ctx.pos],
        weapon_rooms=[val(v) for v in ctx.wroom],
    )


def is_consistent(case: Case) -> bool:
    solver, _ = build_solver(case)
    return _check(solver) == z3.sat


def find_solution(case: Case) -> Solution | None:
    solver, ctx = build_solver(case)
    if _check(solver) != z3.sat:
        return None
    return _extract(solver.model(), ctx)


def solutions(case: Case, limit: int = 10) -> list[Answer]:
    """Distinct (culprit, weapon) answers, found by repeatedly blocking the previous answer."""
    solver, ctx = build_solver(case)
    found: list[Answer] = []
    while len(found) < limit and _check(solver) == z3.sat:
        ans = _extract(solver.model(), ctx).answer
        found.append(ans)
        solver.add(z3.Not(ctx.answer_is(ans)))
    return found


def count_solutions(case: Case, limit: int = 10) -> int:
    return len(solutions(case, limit))


def is_unique(case: Case) -> bool:
    """Find a model, block its (culprit, weapon) answer, and require UNSAT."""
    solver, ctx = build_solver(case)
    if _check(solver) != z3.sat:
        return False
    ans = _extract(solver.model(), ctx).answer
    solver.add(z3.Not(ctx.answer_is(ans)))
    return _check(solver) == z3.unsat


def truth_is_solution(case: Case) -> bool:
    """The ground truth satisfies the world rules and every clue (checked by Z3)."""
    if case.truth is None:
        raise ValueError("case has no ground truth")
    solver, ctx = build_solver(case)
    return _check(solver, *ctx.truth_equalities(case.truth)) == z3.sat


def is_valid(case: Case) -> bool:
    """SPEC §4: truth satisfies all constraints AND the answer is unique."""
    return truth_is_solution(case) and is_unique(case)


class ClueSetChecker:
    """Incremental uniqueness checks over subsets of a clue pool (used by the generator).

    Each pool clue gets an indicator literal; a subset is "unique" iff the subset plus
    "answer != true answer" is UNSAT. Because the ground truth satisfies every pool clue, this is
    equivalent to the find-model + blocking-clause procedure of `is_unique`.
    """

    def __init__(self, case: Case, pool: Sequence) -> None:
        if case.truth is None:
            raise ValueError("generator checks need the ground truth")
        self.solver, self.ctx = build_solver(case, clues=[])
        self.pool = list(pool)
        self.lits = [z3.Bool(f"clue_{i}") for i in range(len(self.pool))]
        for lit, clue in zip(self.lits, self.pool, strict=True):
            self.solver.add(z3.Implies(lit, clue.to_z3(self.ctx)))
        self.block = z3.Bool("block_truth")
        truth = Answer(culprit=case.truth.culprit, weapon=case.truth.weapon)
        self.solver.add(z3.Implies(self.block, z3.Not(self.ctx.answer_is(truth))))
        self.checks = 0

    def unique_with(self, indices: Sequence[int]) -> bool:
        self.checks += 1
        lits = [self.lits[i] for i in indices]
        return _check(self.solver, self.block, *lits) == z3.unsat
