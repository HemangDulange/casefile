import { useCallback, useEffect, useState } from "react";
import { ApiError, api } from "./api";
import { type BoardState, emptyBoard, isPinned, pin } from "./board";
import { AccusePanel } from "./components/AccusePanel";
import { CaseSelect } from "./components/CaseSelect";
import { type ClueFilter, ClueList } from "./components/ClueList";
import { Dossier } from "./components/Dossier";
import { EvidenceBoard } from "./components/EvidenceBoard";
import { MapPanel } from "./components/MapPanel";
import { TimelineGrid } from "./components/TimelineGrid";
import { mentionsSuspect, roomsOf } from "./clueUtil";
import { type GridState, emptyGrid } from "./grid";
import { type Progress, lastCaseId, loadProgress, saveProgress } from "./storage";
import type {
  AccuseResult,
  Difficulty,
  PublicCase,
  Solution,
  WalkthroughStep,
} from "./types";

type Tab = "dossier" | "scene" | "board" | "accuse";

const TABS: { id: Tab; label: string }[] = [
  { id: "dossier", label: "Case file" },
  { id: "scene", label: "Map & timeline" },
  { id: "board", label: "Evidence board" },
  { id: "accuse", label: "Accuse" },
];

export default function App() {
  const [c, setCase] = useState<PublicCase | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("dossier");
  const [grid, setGrid] = useState<GridState>(emptyGrid());
  const [board, setBoard] = useState<BoardState>(emptyBoard());
  const [hints, setHints] = useState<WalkthroughStep[]>([]);
  const [result, setResult] = useState<AccuseResult | null>(null);
  const [solution, setSolution] = useState<Solution | null>(null);
  const [selectedRoom, setSelectedRoom] = useState(0);
  const [selectedSuspect, setSelectedSuspect] = useState<number | null>(null);
  const [detective, setDetective] = useState(false);
  const [filter, setFilter] = useState<ClueFilter>("all");
  const [showHints, setShowHints] = useState(false);
  const [resume, setResume] = useState<PublicCase | null>(null);

  // offer to resume the last case if the server still has it
  useEffect(() => {
    const id = lastCaseId();
    if (!id) return;
    api
      .getCase(id)
      .then(setResume)
      .catch(() => setResume(null));
  }, []);

  const openCase = useCallback((pc: PublicCase) => {
    const saved = loadProgress(pc.id);
    setCase(pc);
    setGrid(saved?.grid ?? emptyGrid());
    setBoard(saved?.board ?? emptyBoard());
    setHints(saved?.hints ?? []);
    setResult(saved?.result ?? null);
    setSolution(null);
    setSelectedRoom(pc.body_room);
    setSelectedSuspect(null);
    setFilter("all");
    setTab(saved?.result ? "accuse" : "dossier");
    setError(null);
    if (saved?.result || pc.accused) {
      api.solution(pc.id).then(setSolution).catch(() => undefined);
    }
  }, []);

  // persist progress
  useEffect(() => {
    if (!c) return;
    const p: Progress = {
      caseId: c.id,
      seed: c.seed,
      difficulty: c.difficulty,
      grid,
      board,
      hints,
      result,
      savedAt: Date.now(),
    };
    saveProgress(p);
  }, [c, grid, board, hints, result]);

  const describe = (err: unknown) =>
    err instanceof ApiError
      ? err.status === 0
        ? "Can't reach the precinct (API). Is the server running?"
        : err.message
      : String(err);

  const newCase = async (opts: { seed?: number; difficulty?: Difficulty }) => {
    setBusy(true);
    setError(null);
    try {
      openCase(await api.createCase(opts));
    } catch (err) {
      setError(describe(err));
    } finally {
      setBusy(false);
    }
  };

  const takeHint = async () => {
    if (!c) return;
    try {
      const h = await api.hint(c.id);
      setHints((prev) => [...prev, h.hint]);
      setCase({ ...c, hints_used: h.hints_used, max_score: h.max_score });
      setShowHints(true);
    } catch (err) {
      setError(describe(err));
    }
  };

  const accuse = async (culprit: number, weapon: number) => {
    if (!c) return;
    setBusy(true);
    try {
      const r = await api.accuse(c.id, culprit, weapon);
      setResult(r);
      setCase({ ...c, accused: true });
      setSolution(await api.solution(c.id));
    } catch (err) {
      setError(describe(err));
    } finally {
      setBusy(false);
    }
  };

  if (!c) {
    return (
      <CaseSelect
        busy={busy}
        error={error}
        resumeTitle={resume?.title ?? null}
        onNew={newCase}
        onResume={() => resume && openCase(resume)}
      />
    );
  }

  const hintsLeft = c.hints_available - c.hints_used;
  const litRooms =
    detective && selectedSuspect !== null
      ? c.clues
          .filter((cl) => mentionsSuspect(cl, selectedSuspect))
          .flatMap((cl) => roomsOf(cl, c.body_room))
      : [];

  return (
    <div className={`app ${detective ? "detective" : ""}`}>
      <div className="rain" aria-hidden />
      <header className="topbar">
        <button className="logo-small" onClick={() => setCase(null)} title="Back to the archive">
          CASEFILE
        </button>
        <div className="case-title">
          <h1>{c.title}</h1>
          <span className="meta">
            No. {c.seed} · <span className={`diff diff-${c.difficulty}`}>{c.difficulty}</span>
          </span>
        </div>
        <div className="tools">
          <label className="toggle" title="Highlight evidence about the selected suspect">
            <input
              type="checkbox"
              checked={detective}
              onChange={(e) => setDetective(e.target.checked)}
            />
            <span>Detective mode</span>
          </label>
          <button
            className="hint-btn"
            onClick={takeHint}
            disabled={hintsLeft <= 0 || result !== null}
            title="Each hint costs 15% of the case's points"
          >
            Hint <span className="counter">{c.hints_used}</span>
          </button>
          {hints.length > 0 && (
            <button className="ghost" onClick={() => setShowHints((v) => !v)}>
              {showHints ? "Hide hints" : "Show hints"}
            </button>
          )}
          <span className="score-pill" title="Maximum score still available">
            {c.max_score} pts
          </span>
        </div>
      </header>

      {detective && (
        <div className="detective-bar">
          {selectedSuspect === null
            ? "Detective mode: pick a suspect in the case file to light up every clue about them."
            : `Following ${c.suspects[selectedSuspect].name}.`}
          <select
            value={selectedSuspect ?? ""}
            onChange={(e) =>
              setSelectedSuspect(e.target.value === "" ? null : Number(e.target.value))
            }
          >
            <option value="">— suspect —</option>
            {c.suspects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </div>
      )}

      {showHints && hints.length > 0 && (
        <section className="hints">
          <h2>Notes from the Nightjar</h2>
          <ol>
            {hints.map((h) => (
              <li key={h.index}>{h.text}</li>
            ))}
          </ol>
        </section>
      )}

      {error && (
        <p className="error banner" onClick={() => setError(null)}>
          {error}
        </p>
      )}

      <nav className="tabs" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={tab === t.id}
            className={tab === t.id ? "on" : ""}
            onClick={() => setTab(t.id)}
          >
            {t.label}
            {t.id === "board" && board.pins.length > 0 && (
              <span className="count">{board.pins.length}</span>
            )}
          </button>
        ))}
      </nav>

      <main className="layout">
        <div className="main-col">
          {tab === "dossier" && (
            <Dossier c={c} selectedSuspect={selectedSuspect} onSelectSuspect={setSelectedSuspect} />
          )}
          {tab === "scene" && (
            <div className="scene">
              <section className="paper map-wrap">
                <h2>Floor plan — {c.setting}</h2>
                <p className="muted">
                  Click a room to see its evidence and to edit its layer of the timeline. ✕ marks
                  where the body was found.
                </p>
                <MapPanel
                  c={c}
                  selectedRoom={selectedRoom}
                  onSelectRoom={(r) => {
                    setSelectedRoom(r);
                    setFilter("room");
                  }}
                  highlightRooms={litRooms}
                />
              </section>
              <section className="paper">
                <TimelineGrid
                  c={c}
                  grid={grid}
                  room={selectedRoom}
                  selectedSuspect={selectedSuspect}
                  onChange={setGrid}
                />
              </section>
            </div>
          )}
          {tab === "board" && (
            <EvidenceBoard
              c={c}
              board={board}
              onChange={setBoard}
              detectiveMode={detective}
              selectedSuspect={selectedSuspect}
            />
          )}
          {tab === "accuse" && (
            <AccusePanel
              c={c}
              result={result}
              solution={solution}
              busy={busy}
              onAccuse={accuse}
            />
          )}
        </div>
        <ClueList
          c={c}
          filter={filter}
          onFilter={setFilter}
          selectedRoom={selectedRoom}
          selectedSuspect={selectedSuspect}
          detectiveMode={detective}
          pinned={(id) => isPinned(board, id)}
          onPin={(id) =>
            setBoard((b) => pin(b, id, 24 + (b.pins.length % 3) * 250, 24 + Math.floor(b.pins.length / 3) * 235))
          }
        />
      </main>
    </div>
  );
}
