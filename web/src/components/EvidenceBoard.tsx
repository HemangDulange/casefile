import { useRef, useState } from "react";
import { type BoardState, hasLink, movePin, setNote, toggleLink, unpin } from "../board";
import { mentionsSuspect } from "../clueUtil";
import type { PublicCase } from "../types";
import { ClueCardBody } from "./ClueList";

interface Props {
  c: PublicCase;
  board: BoardState;
  onChange: (b: BoardState) => void;
  detectiveMode: boolean;
  selectedSuspect: number | null;
}

const CARD_W = 230;
const CARD_H = 150;

export function EvidenceBoard({ c, board, onChange, detectiveMode, selectedSuspect }: Props) {
  const [linkFrom, setLinkFrom] = useState<number | null>(null);
  const drag = useRef<{ id: number; dx: number; dy: number } | null>(null);
  const areaRef = useRef<HTMLDivElement>(null);
  const byId = new Map(c.clues.map((cl) => [cl.id, cl]));
  const pinById = new Map(board.pins.map((p) => [p.clueId, p]));

  const onPointerMove = (e: React.PointerEvent) => {
    if (!drag.current || !areaRef.current) return;
    const rect = areaRef.current.getBoundingClientRect();
    onChange(
      movePin(
        board,
        drag.current.id,
        e.clientX - rect.left - drag.current.dx,
        e.clientY - rect.top - drag.current.dy,
      ),
    );
  };

  const clickString = (id: number) => {
    if (linkFrom === null) setLinkFrom(id);
    else {
      onChange(toggleLink(board, linkFrom, id));
      setLinkFrom(null);
    }
  };

  const height = Math.max(520, ...board.pins.map((p) => p.y + CARD_H + 40));

  return (
    <div className="board-wrap">
      <p className="board-help">
        Pin evidence from the list, drag cards around, and click <b>String</b> on two cards to
        tie them together (again to cut it). {linkFrom !== null && <b>Pick the second card…</b>}
      </p>
      <div
        className="board"
        ref={areaRef}
        style={{ height }}
        onPointerMove={onPointerMove}
        onPointerUp={() => (drag.current = null)}
        onPointerLeave={() => (drag.current = null)}
      >
        <svg className="strings" width="100%" height={height}>
          {board.links.map(([a, b]) => {
            const p = pinById.get(a);
            const q = pinById.get(b);
            if (!p || !q) return null;
            const x1 = p.x + CARD_W / 2;
            const y1 = p.y + 6;
            const x2 = q.x + CARD_W / 2;
            const y2 = q.y + 6;
            const sag = 30 + Math.abs(x2 - x1) * 0.08;
            return (
              <path
                key={`${a}-${b}`}
                d={`M${x1},${y1} Q${(x1 + x2) / 2},${Math.max(y1, y2) + sag} ${x2},${y2}`}
                className="string"
              />
            );
          })}
        </svg>
        {board.pins.length === 0 && (
          <p className="board-empty">The cork is bare. Pin some evidence.</p>
        )}
        {board.pins.map((p) => {
          const clue = byId.get(p.clueId);
          if (!clue) return null;
          const lit = detectiveMode && mentionsSuspect(clue, selectedSuspect);
          return (
            <div
              key={p.clueId}
              className={`card ${lit ? "lit" : ""} ${linkFrom === p.clueId ? "linking" : ""}`}
              style={{ left: p.x, top: p.y, width: CARD_W }}
            >
              <div
                className="card-grip"
                onPointerDown={(e) => {
                  const rect = (e.currentTarget.parentElement as HTMLElement).getBoundingClientRect();
                  drag.current = { id: p.clueId, dx: e.clientX - rect.left, dy: e.clientY - rect.top };
                }}
                title="Drag"
              >
                <span className="tack" />
              </div>
              <ClueCardBody clue={clue} />
              <textarea
                placeholder="Notes…"
                value={p.note}
                onChange={(e) => onChange(setNote(board, p.clueId, e.target.value))}
              />
              <div className="card-actions">
                <button onClick={() => clickString(p.clueId)}>
                  {linkFrom === p.clueId ? "Cancel" : "String"}
                </button>
                <button onClick={() => onChange(unpin(board, p.clueId))}>Unpin</button>
                {linkFrom !== null && linkFrom !== p.clueId && hasLink(board, linkFrom, p.clueId) && (
                  <span className="muted">linked</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
