import { useMemo } from "react";
import { roomsOf } from "../clueUtil";
import { layoutGraph, separateBoxes } from "../layout";
import type { PublicCase } from "../types";

interface Props {
  c: PublicCase;
  selectedRoom: number;
  onSelectRoom: (room: number) => void;
  highlightRooms?: number[];
}

const W = 640;
const H = 380;
const BOX_W = 132;
const BOX_H = 40;

export function MapPanel({ c, selectedRoom, onSelectRoom, highlightRooms = [] }: Props) {
  const pts = useMemo(
    () => layoutGraph(c.map.rooms.length, c.map.edges),
    [c.map.rooms.length, c.map.edges],
  );
  const clueCount = useMemo(() => {
    const counts = new Array(c.map.rooms.length).fill(0);
    for (const clue of c.clues) for (const r of roomsOf(clue, c.body_room)) counts[r]++;
    return counts;
  }, [c]);
  const centres = useMemo(
    () =>
      separateBoxes(
        pts.map((p) => ({
          x: BOX_W / 2 + 6 + p.x * (W - BOX_W - 12),
          y: BOX_H / 2 + 6 + p.y * (H - BOX_H - 12),
        })),
        BOX_W,
        BOX_H,
        W,
        H,
      ),
    [pts],
  );
  const px = (i: number) => centres[i];

  return (
    <svg className="map" viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Floor plan">
      <defs>
        <pattern id="grain" width="6" height="6" patternUnits="userSpaceOnUse">
          <path d="M0 6L6 0" stroke="rgba(255,255,255,0.025)" />
        </pattern>
      </defs>
      <rect width={W} height={H} fill="url(#grain)" />
      {c.map.edges.map(([a, b]) => {
        const p = px(a);
        const q = px(b);
        return (
          <line
            key={`${a}-${b}`}
            x1={p.x}
            y1={p.y}
            x2={q.x}
            y2={q.y}
            className={`corridor ${a === selectedRoom || b === selectedRoom ? "near" : ""}`}
          />
        );
      })}
      {c.map.rooms.map((room) => {
        const p = px(room.id);
        const cls = [
          "room",
          room.id === selectedRoom ? "selected" : "",
          room.id === c.body_room ? "scene" : "",
          highlightRooms.includes(room.id) ? "lit" : "",
        ].join(" ");
        return (
          <g
            key={room.id}
            className={cls}
            transform={`translate(${p.x - BOX_W / 2}, ${p.y - BOX_H / 2})`}
            onClick={() => onSelectRoom(room.id)}
            role="button"
            tabIndex={0}
            aria-label={`${room.name}${room.id === c.body_room ? " (crime scene)" : ""}`}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") onSelectRoom(room.id);
            }}
          >
            <rect width={BOX_W} height={BOX_H} rx={4} />
            <text x={BOX_W / 2} y={BOX_H / 2 + 4} textAnchor="middle">
              {room.name}
            </text>
            {room.id === c.body_room && (
              <text className="scene-mark" x={8} y={13}>
                ✕
              </text>
            )}
            {clueCount[room.id] > 0 && (
              <g transform={`translate(${BOX_W - 8}, 0)`}>
                <circle r={9} className="badge" />
                <text className="badge-text" y={4} textAnchor="middle">
                  {clueCount[room.id]}
                </text>
              </g>
            )}
          </g>
        );
      })}
    </svg>
  );
}
