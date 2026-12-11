"""In-memory case store with an LRU cap."""

from __future__ import annotations

import threading
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field

from casefile.case import Case

DEFAULT_CAPACITY = 256


@dataclass
class Accusation:
    culprit: int
    weapon: int
    culprit_correct: bool
    weapon_correct: bool
    score: int


@dataclass
class CaseSession:
    id: str
    case: Case  # full case incl. ground truth — never serialised directly
    hints_used: int = 0
    accusation: Accusation | None = None
    extra: dict = field(default_factory=dict)


class CaseStore:
    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self._items: OrderedDict[str, CaseSession] = OrderedDict()
        self._lock = threading.Lock()

    def add(self, case: Case) -> CaseSession:
        session = CaseSession(id=uuid.uuid4().hex[:12], case=case)
        with self._lock:
            self._items[session.id] = session
            while len(self._items) > self.capacity:
                self._items.popitem(last=False)
        return session

    def get(self, case_id: str) -> CaseSession | None:
        with self._lock:
            session = self._items.get(case_id)
            if session is not None:
                self._items.move_to_end(case_id)
            return session

    def __len__(self) -> int:
        return len(self._items)

    def __contains__(self, case_id: str) -> bool:
        return case_id in self._items
