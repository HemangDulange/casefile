"""Rule-based "human" solver (no Z3) used to rate difficulty and produce a walkthrough.

It keeps candidate sets (as bitmasks) and applies the kind of deductions a person would make with
a pencil and a grid:

* direct clue elimination (sightings, absences, forensics, weapon locations, time of death)
* movement/adjacency propagation, forwards and backwards in time
* the murder rule (culprit alone in the body room at the murder time)
* weapon reasoning (distinct rooms; the murder weapon is the one in the body room)
* statements of cleared suspects become facts; a statement that cannot be true unmasks the liar
* case splitting: assume something, propagate, and drop the assumption if it leads to a
  contradiction (depth 1), or assume something and then case-split inside it (depth 2)

Every rule is sound, so whenever the solver finishes its answer is the ground truth.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .case import Case
from .model import Difficulty, WalkthroughStep
from .summary import summarize

MAX_DEPTH = 2


class Contradiction(Exception):
    pass


def bits(mask: int) -> list[int]:
    out = []
    i = 0
    while mask:
        if mask & 1:
            out.append(i)
        mask >>= 1
        i += 1
    return out


def popcount(mask: int) -> int:
    return bin(mask).count("1")


def single(mask: int) -> bool:
    return mask != 0 and mask & (mask - 1) == 0


@dataclass
class State:
    cand: list[list[int]]
    culprits: int
    weapons: int
    slots: int
    wrooms: list[int]
    lie_used: bool = False

    def copy(self) -> State:
        return State(
            cand=[row[:] for row in self.cand],
            culprits=self.culprits,
            weapons=self.weapons,
            slots=self.slots,
            wrooms=self.wrooms[:],
            lie_used=self.lie_used,
        )

    def solved(self) -> bool:
        return single(self.culprits) and single(self.weapons)


@dataclass(frozen=True)
class Hypothesis:
    kind: str  # culprit | weapon | slot | cell
    a: int
    b: int = 0
    c: int = 0


@dataclass
class Rating:
    difficulty: Difficulty
    finished: bool
    max_split_depth: int
    lie_used: bool
    culprit: int | None
    weapon: int | None
    steps: list[WalkthroughStep] = field(default_factory=list)


class HumanSolver:
    def __init__(self, case: Case) -> None:
        self.case = case
        self.n_rooms = len(case.map.rooms)
        self.n_sus = len(case.suspects)
        self.n_weap = len(case.weapons)
        self.n_slots = case.n_slots
        self.body = case.body_room
        self.body_bit = 1 << self.body
        moves = case.map.moves()
        self.move_mask = [sum(1 << x for x in moves[r]) for r in range(self.n_rooms)]
        self.reach = [0] * (1 << self.n_rooms)
        for m in range(1, 1 << self.n_rooms):
            low = (m & -m).bit_length() - 1
            self.reach[m] = self.reach[m & (m - 1)] | self.move_mask[low]
        self.together = [c for c in case.clues if c.kind == "together"]
        self.statements = [c for c in case.clues if c.is_statement]
        self.steps: list[WalkthroughStep] = []

    # --- naming helpers ------------------------------------------------------------------
    def sname(self, s: int) -> str:
        return self.case.suspects[s].name

    def rname(self, r: int) -> str:
        return self.case.map.rooms[r].name

    def tname(self, t: int) -> str:
        return self.case.slots[t].label

    def rooms_text(self, mask: int) -> str:
        names = [f"the {self.rname(r)}" for r in bits(mask)]
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]

    def record(self, rule: str, text: str, depth: int = 0) -> None:
        self.steps.append(
            WalkthroughStep(index=len(self.steps) + 1, rule=rule, text=text, split_depth=depth)
        )

    # --- initial state from the hard clues -------------------------------------------------
    def initial_state(self, record: bool) -> State:
        full_rooms = (1 << self.n_rooms) - 1
        st = State(
            cand=[[full_rooms] * self.n_slots for _ in range(self.n_sus)],
            culprits=sum(1 << s.id for s in self.case.suspects if s.motive),
            weapons=(1 << self.n_weap) - 1,
            slots=(1 << self.n_slots) - 1,
            wrooms=[full_rooms] * self.n_weap,
        )
        if record:
            no_motive = [s.name for s in self.case.suspects if not s.motive]
            if no_motive:
                self.record(
                    "motive",
                    "Only someone with a motive could have done it, which clears "
                    + ", ".join(no_motive)
                    + ".",
                )
        for clue in self.case.clues:
            k = clue.kind
            if k == "sighting":
                st.cand[clue.suspect][clue.slot] &= 1 << clue.room
            elif k == "absence":
                st.cand[clue.suspect][clue.slot] &= ~(1 << clue.room)
            elif k == "weapon_location":
                st.wrooms[clue.weapon] &= 1 << clue.room
            elif k == "time_of_death":
                st.slots &= sum(1 << t for t in range(clue.earliest, clue.latest + 1))
            elif k in ("handedness", "shoe_size", "height"):
                before = st.culprits
                st.culprits &= sum(1 << s for s in clue.matching(self.case.suspects))
                if record and st.culprits != before:
                    cleared = [self.sname(s) for s in bits(before & ~st.culprits)]
                    self.record(
                        "forensic",
                        f"Clue #{clue.id}: {summarize(clue, self.case)} "
                        f"That rules out {', '.join(cleared)}.",
                    )
                continue
            else:
                continue
            if record:
                self.record("clue", f"Clue #{clue.id}: {summarize(clue, self.case)}")
        self.check(st)
        return st

    # --- propagation ---------------------------------------------------------------------
    def check(self, st: State) -> None:
        if not st.culprits:
            raise Contradiction("nobody could be the killer")
        if not st.weapons:
            raise Contradiction("no weapon fits")
        if not st.slots:
            raise Contradiction("the murder could not have happened at any time")
        for s in range(self.n_sus):
            for t in range(self.n_slots):
                if not st.cand[s][t]:
                    raise Contradiction(
                        f"{self.sname(s)} would have been nowhere at {self.tname(t)}"
                    )
        for w in range(self.n_weap):
            if not st.wrooms[w]:
                raise Contradiction(f"the {self.case.weapons[w].name} would be in no room")

    def propagate(self, st: State, record: bool) -> None:
        changed = True
        while changed:
            changed = False
            changed |= self._together(st)
            changed |= self._statements(st, record)
            changed |= self._movement(st, record)
            changed |= self._murder(st, record)
            changed |= self._weapons(st, record)
            self.check(st)

    def _together(self, st: State) -> bool:
        changed = False
        for c in self.together:
            m = st.cand[c.a][c.slot] & st.cand[c.b][c.slot]
            if m != st.cand[c.a][c.slot] or m != st.cand[c.b][c.slot]:
                st.cand[c.a][c.slot] = st.cand[c.b][c.slot] = m
                changed = True
        return changed

    def _statements(self, st: State, record: bool) -> bool:
        changed = False
        for c in self.statements:
            s, t = c.suspect, c.slot
            cleared = not (st.culprits >> s) & 1
            if c.kind == "alibi_location":
                claim = 1 << c.room
                if cleared:
                    if st.cand[s][t] & claim != st.cand[s][t]:
                        st.cand[s][t] &= claim
                        changed = True
                        if record:
                            self.record(
                                "statement",
                                f"{self.sname(s)} is in the clear, so clue #{c.id} is true: "
                                f"{summarize(c, self.case)[:-1].replace('claims to have', 'had')}.",
                            )
                elif not st.cand[s][t] & claim:
                    changed |= self._unmask(st, c, record)
            else:  # alibi_companion
                o = c.other
                if cleared:
                    m = st.cand[s][t] & st.cand[o][t]
                    if m != st.cand[s][t] or m != st.cand[o][t]:
                        st.cand[s][t] = st.cand[o][t] = m
                        changed = True
                        if record:
                            self.record(
                                "statement",
                                f"{self.sname(s)} is in the clear, so clue #{c.id} is true: "
                                f"{self.sname(s)} and {self.sname(o)} were together at "
                                f"{self.tname(t)}.",
                            )
                elif not st.cand[s][t] & st.cand[o][t]:
                    changed |= self._unmask(st, c, record)
        return changed

    def _unmask(self, st: State, clue, record: bool) -> bool:
        s = clue.suspect
        if st.culprits == 1 << s:
            return False
        st.culprits &= 1 << s
        st.lie_used = True
        if record:
            self.record(
                "lie",
                f"Clue #{clue.id} cannot be true: {summarize(clue, self.case)} "
                f"Innocent people never lie, so {self.sname(s)} is lying — and only the killer "
                "lies.",
            )
        return True

    def _movement(self, st: State, record: bool) -> bool:
        changed = False
        reach = self.reach
        for s in range(self.n_sus):
            row = st.cand[s]
            for t in range(self.n_slots - 1):  # forwards
                m = row[t + 1] & reach[row[t]]
                if m != row[t + 1]:
                    row[t + 1] = m
                    changed = True
                    if record and single(m):
                        self.record(
                            "movement",
                            f"{self.sname(s)} can only have been in {self.rooms_text(m)} at "
                            f"{self.tname(t + 1)} — nowhere else is reachable in time.",
                        )
            for t in range(self.n_slots - 1, 0, -1):  # backwards
                m = row[t - 1] & reach[row[t]]
                if m != row[t - 1]:
                    row[t - 1] = m
                    changed = True
                    if record and single(m):
                        self.record(
                            "movement",
                            f"{self.sname(s)} must have been in {self.rooms_text(m)} at "
                            f"{self.tname(t - 1)} to get where they were next.",
                        )
        return changed

    def _murder(self, st: State, record: bool) -> bool:
        changed = False
        body = self.body_bit
        room = self.rname(self.body)
        for t in bits(st.slots):
            sure = [s for s in range(self.n_sus) if st.cand[s][t] == body]
            possible = [s for s in bits(st.culprits) if st.cand[s][t] & body]
            reason = None
            if len(sure) >= 2:
                reason = (
                    f"{self.sname(sure[0])} and {self.sname(sure[1])} were both in the {room}, "
                    "so the killer was not alone"
                )
            elif sure and not (st.culprits >> sure[0]) & 1:
                reason = f"{self.sname(sure[0])}, who is in the clear, was in the {room}"
            elif not possible:
                reason = f"no possible killer could have been in the {room}"
            if reason:
                st.slots &= ~(1 << t)
                changed = True
                if record:
                    self.record(
                        "murder_time",
                        f"The murder did not happen at {self.tname(t)}: {reason}.",
                    )
        for s in bits(st.culprits):
            if not any(st.cand[s][t] & body for t in bits(st.slots)):
                st.culprits &= ~(1 << s)
                changed = True
                if record:
                    self.record(
                        "eliminate",
                        f"{self.sname(s)} was never in the {room} at a possible murder time, "
                        "so they are in the clear.",
                    )
        if single(st.slots):
            m = bits(st.slots)[0]
            sure = [s for s in range(self.n_sus) if st.cand[s][m] == body]
            if sure and st.culprits != 1 << sure[0] and (st.culprits >> sure[0]) & 1:
                st.culprits = 1 << sure[0]
                changed = True
                if record:
                    self.record(
                        "culprit",
                        f"The murder happened at {self.tname(m)} and {self.sname(sure[0])} was in "
                        f"the {room} then — they were alone with the victim.",
                    )
            for s in range(self.n_sus):
                if not (st.culprits >> s) & 1 and st.cand[s][m] & body:
                    st.cand[s][m] &= ~body
                    changed = True
            if single(st.culprits):
                c = bits(st.culprits)[0]
                if st.cand[c][m] != body:
                    st.cand[c][m] &= body
                    changed = True
        return changed

    def _weapons(self, st: State, record: bool) -> bool:
        changed = False
        for w in range(self.n_weap):
            if single(st.wrooms[w]):
                for o in range(self.n_weap):
                    if o != w and st.wrooms[o] & st.wrooms[w]:
                        st.wrooms[o] &= ~st.wrooms[w]
                        changed = True
        in_body = sum(1 << w for w in range(self.n_weap) if st.wrooms[w] & self.body_bit)
        new = st.weapons & in_body
        if new != st.weapons:
            st.weapons = new
            changed = True
            if record and single(new):
                self.record(
                    "weapon",
                    f"Only the {self.case.weapons[bits(new)[0]].name} can have been kept in the "
                    f"{self.rname(self.body)} — that is the murder weapon.",
                )
        for w in range(self.n_weap):
            if not (st.weapons >> w) & 1 and st.wrooms[w] & self.body_bit:
                st.wrooms[w] &= ~self.body_bit
                changed = True
        if single(st.weapons):
            w = bits(st.weapons)[0]
            if st.wrooms[w] != self.body_bit:
                st.wrooms[w] &= self.body_bit
                changed = True
        return changed

    # --- case splitting ------------------------------------------------------------------
    def hypotheses(self, st: State, cells: bool = True) -> list[Hypothesis]:
        hs: list[Hypothesis] = []
        if not single(st.culprits):
            hs += [Hypothesis("culprit", s) for s in bits(st.culprits)]
        if not single(st.slots):
            hs += [Hypothesis("slot", t) for t in bits(st.slots)]
        if not single(st.weapons):
            hs += [Hypothesis("weapon", w) for w in bits(st.weapons)]
        if cells:
            for s in range(self.n_sus):
                for t in range(self.n_slots):
                    if popcount(st.cand[s][t]) == 2:
                        hs += [Hypothesis("cell", s, t, r) for r in bits(st.cand[s][t])]
        return hs

    def assume(self, st: State, h: Hypothesis, negate: bool) -> None:
        if h.kind == "culprit":
            st.culprits = st.culprits & ~(1 << h.a) if negate else st.culprits & (1 << h.a)
        elif h.kind == "slot":
            st.slots = st.slots & ~(1 << h.a) if negate else st.slots & (1 << h.a)
        elif h.kind == "weapon":
            st.weapons = st.weapons & ~(1 << h.a) if negate else st.weapons & (1 << h.a)
        else:
            cell = st.cand[h.a][h.b]
            st.cand[h.a][h.b] = cell & ~(1 << h.c) if negate else cell & (1 << h.c)
        self.check(st)

    def describe(self, h: Hypothesis) -> str:
        if h.kind == "culprit":
            return f"{self.sname(h.a)} is the killer"
        if h.kind == "slot":
            return f"the murder happened at {self.tname(h.a)}"
        if h.kind == "weapon":
            return f"the {self.case.weapons[h.a].name} is the murder weapon"
        return f"{self.sname(h.a)} was in the {self.rname(h.c)} at {self.tname(h.b)}"

    def refutes(self, st: State, h: Hypothesis, depth: int) -> str | None:
        """Return the contradiction message if assuming h is impossible (searching `depth`)."""
        trial = st.copy()
        try:
            self.assume(trial, h, negate=False)
            self.propagate(trial, record=False)
            if depth > 1:
                while not trial.solved():
                    if self.split_once(trial, depth - 1, record=False) is None:
                        break
        except Contradiction as exc:
            return str(exc)
        return None

    def split_once(self, st: State, depth: int, record: bool) -> Hypothesis | None:
        """Find and apply one refuted hypothesis at exactly this depth. None if stuck."""
        for h in self.hypotheses(st, cells=depth == 1):
            reason = self.refutes(st, h, depth)
            if reason is not None:
                if record:
                    self.record(
                        "split",
                        f"Suppose {self.describe(h)}. Following that through: {reason}. "
                        "That is impossible, so it can be ruled out.",
                        depth=depth,
                    )
                self.assume(st, h, negate=True)
                self.propagate(st, record=record)
                return h
        return None

    # --- driver --------------------------------------------------------------------------
    def solve(self) -> Rating:
        self.steps = []
        st = self.initial_state(record=True)
        self.propagate(st, record=True)
        depth_used = 0
        while not st.solved():
            if self.split_once(st, 1, record=True) is not None:
                depth_used = max(depth_used, 1)
                continue
            if self.split_once(st, MAX_DEPTH, record=True) is not None:
                depth_used = MAX_DEPTH
                continue
            break
        finished = st.solved()
        culprit = bits(st.culprits)[0] if single(st.culprits) else None
        weapon = bits(st.weapons)[0] if single(st.weapons) else None
        if finished:
            self.record(
                "solved",
                f"{self.sname(culprit)} killed {self.case.victim.name} in the "
                f"{self.rname(self.body)} with the {self.case.weapons[weapon].name}.",
            )
        if depth_used >= 2 or st.lie_used or not finished:
            difficulty: Difficulty = "hard"
        elif depth_used == 1:
            difficulty = "medium"
        else:
            difficulty = "easy"
        return Rating(
            difficulty=difficulty,
            finished=finished,
            max_split_depth=depth_used,
            lie_used=st.lie_used,
            culprit=culprit,
            weapon=weapon,
            steps=list(self.steps),
        )


def rate_case(case: Case) -> Rating:
    return HumanSolver(case).solve()
