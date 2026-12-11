"""Casefile HTTP API.

Run: uvicorn casefile_api.main:app --reload
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from casefile import GENERATOR_VERSION, __version__
from casefile.clues import Clue
from casefile.generator import GenerationError, generate_case
from casefile.model import Map, Suspect, TimeSlot, Victim, WalkthroughStep, Weapon

from .store import DEFAULT_CAPACITY, Accusation, CaseSession, CaseStore

BASE_SCORE = {"easy": 500, "medium": 750, "hard": 1000}
HINT_PENALTY = 0.15  # each hint removes 15% of the base score
WEAPON_MISS_FACTOR = 0.5  # right culprit, wrong weapon


# --- schemas ---------------------------------------------------------------------------------


class CreateCaseRequest(BaseModel):
    seed: int | None = Field(default=None, ge=0, le=2**31 - 1)
    difficulty: Literal["easy", "medium", "hard"] | None = None


class PublicCase(BaseModel):
    """Everything the player may see. Deliberately has no truth/walkthrough fields."""

    id: str
    seed: int
    generator_version: str
    title: str
    intro: str
    setting: str
    difficulty: str | None
    map: Map
    slots: list[TimeSlot]
    suspects: list[Suspect]
    weapons: list[Weapon]
    victim: Victim
    body_room: int
    clues: list[Clue]
    hints_used: int
    hints_available: int
    accused: bool
    max_score: int


class AccuseRequest(BaseModel):
    culprit: int = Field(ge=0)
    weapon: int = Field(ge=0)


class AccuseResponse(BaseModel):
    correct: bool
    culprit_correct: bool
    weapon_correct: bool
    score: int
    max_score: int
    hints_used: int


class HintResponse(BaseModel):
    hint: WalkthroughStep
    hints_used: int
    hints_remaining: int
    max_score: int


class SolutionResponse(BaseModel):
    culprit: int
    weapon: int
    murder_room: int
    murder_slot: int
    positions: list[list[int]]
    weapon_rooms: list[int]
    walkthrough: list[WalkthroughStep]
    your_accusation: AccuseRequest
    score: int


class Health(BaseModel):
    status: str
    version: str
    generator_version: str
    cases_in_memory: int


# --- helpers ---------------------------------------------------------------------------------


def hint_steps(session: CaseSession) -> list[WalkthroughStep]:
    """Walkthrough steps usable as hints: everything except the final 'solved' reveal."""
    steps = session.case.walkthrough
    return [s for s in steps if s.rule != "solved"]


def max_score(session: CaseSession) -> int:
    base = BASE_SCORE.get(session.case.difficulty or "medium", 750)
    return max(0, round(base * (1 - HINT_PENALTY * session.hints_used)))


def public_case(session: CaseSession) -> PublicCase:
    c = session.case
    return PublicCase(
        id=session.id,
        seed=c.seed,
        generator_version=c.generator_version,
        title=c.title,
        intro=c.intro,
        setting=c.setting,
        difficulty=c.difficulty,
        map=c.map,
        slots=c.slots,
        suspects=c.suspects,
        weapons=c.weapons,
        victim=c.victim,
        body_room=c.body_room,
        clues=c.clues,
        hints_used=session.hints_used,
        hints_available=len(hint_steps(session)),
        accused=session.accusation is not None,
        max_score=max_score(session),
    )


# --- app -------------------------------------------------------------------------------------


def create_app(capacity: int = DEFAULT_CAPACITY, web_dist: str | None = None) -> FastAPI:
    app = FastAPI(
        title="Casefile API",
        version=__version__,
        description="Procedural noir detective cases, each proven uniquely solvable with Z3.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    store = CaseStore(capacity)
    app.state.store = store
    router = APIRouter()

    def get_session(case_id: str) -> CaseSession:
        session = store.get(case_id)
        if session is None:
            raise HTTPException(status_code=404, detail="case not found")
        return session

    @router.get("/health", response_model=Health)
    def health() -> Health:
        return Health(
            status="ok",
            version=__version__,
            generator_version=GENERATOR_VERSION,
            cases_in_memory=len(store),
        )

    @router.post("/cases", response_model=PublicCase, status_code=201)
    def create_case(req: CreateCaseRequest | None = None) -> PublicCase:
        req = req or CreateCaseRequest()
        seed = req.seed if req.seed is not None else secrets.randbelow(2**31)
        try:
            case = generate_case(seed, req.difficulty)
        except GenerationError as exc:  # pragma: no cover - not seen in 10k benchmark
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return public_case(store.add(case))

    @router.get("/cases/{case_id}", response_model=PublicCase)
    def get_case(case_id: str) -> PublicCase:
        return public_case(get_session(case_id))

    @router.post("/cases/{case_id}/accuse", response_model=AccuseResponse)
    def accuse(case_id: str, req: AccuseRequest) -> AccuseResponse:
        session = get_session(case_id)
        case = session.case
        if req.culprit >= len(case.suspects):
            raise HTTPException(status_code=422, detail="unknown suspect")
        if req.weapon >= len(case.weapons):
            raise HTTPException(status_code=422, detail="unknown weapon")
        if session.accusation is not None:
            raise HTTPException(status_code=409, detail="an accusation was already made")
        truth = case.truth
        assert truth is not None
        culprit_ok = req.culprit == truth.culprit
        weapon_ok = req.weapon == truth.weapon
        top = max_score(session)
        if culprit_ok and weapon_ok:
            score = top
        elif culprit_ok:
            score = round(top * WEAPON_MISS_FACTOR)
        else:
            score = 0
        session.accusation = Accusation(
            culprit=req.culprit,
            weapon=req.weapon,
            culprit_correct=culprit_ok,
            weapon_correct=weapon_ok,
            score=score,
        )
        return AccuseResponse(
            correct=culprit_ok and weapon_ok,
            culprit_correct=culprit_ok,
            weapon_correct=weapon_ok,
            score=score,
            max_score=top,
            hints_used=session.hints_used,
        )

    @router.post("/cases/{case_id}/hint", response_model=HintResponse)
    def hint(case_id: str) -> HintResponse:
        session = get_session(case_id)
        steps = hint_steps(session)
        if session.hints_used >= len(steps):
            raise HTTPException(status_code=409, detail="no more hints")
        step = steps[session.hints_used]
        if session.accusation is None:
            session.hints_used += 1
            used = session.hints_used
        else:  # after the accusation hints are free and don't move the counter
            used = session.hints_used
        return HintResponse(
            hint=step,
            hints_used=used,
            hints_remaining=len(steps) - used,
            max_score=max_score(session),
        )

    @router.get("/cases/{case_id}/solution", response_model=SolutionResponse)
    def solution(case_id: str) -> SolutionResponse:
        session = get_session(case_id)
        if session.accusation is None:
            raise HTTPException(status_code=403, detail="make an accusation first")
        truth = session.case.truth
        assert truth is not None
        acc = session.accusation
        return SolutionResponse(
            culprit=truth.culprit,
            weapon=truth.weapon,
            murder_room=truth.murder_room,
            murder_slot=truth.murder_slot,
            positions=truth.positions,
            weapon_rooms=truth.weapon_rooms,
            walkthrough=session.case.walkthrough,
            your_accusation=AccuseRequest(culprit=acc.culprit, weapon=acc.weapon),
            score=acc.score,
        )

    # same routes at the root (documented) and under /api (used by the web app)
    app.include_router(router)
    app.include_router(router, prefix="/api", include_in_schema=False)

    if web_dist and Path(web_dist).is_dir():
        dist = Path(web_dist).resolve()
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            target = (dist / path).resolve()
            if path and target.is_file() and target.is_relative_to(dist):
                return FileResponse(target)
            return FileResponse(dist / "index.html")

    return app


app = create_app(
    capacity=int(os.environ.get("CASEFILE_STORE_CAPACITY", DEFAULT_CAPACITY)),
    web_dist=os.environ.get("CASEFILE_WEB_DIST"),
)
