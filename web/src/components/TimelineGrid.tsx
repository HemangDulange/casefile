import { type GridState, cellSummary, cycleMark, getMark } from "../grid";
import type { PublicCase } from "../types";

interface Props {
  c: PublicCase;
  grid: GridState;
  room: number;
  selectedSuspect: number | null;
  readOnly?: boolean;
  murderSlot?: number | null;
  onChange?: (g: GridState) => void;
}

const SYMBOL = { here: "●", not: "✕", unknown: "" } as const;

export function TimelineGrid({
  c,
  grid,
  room,
  selectedSuspect,
  readOnly = false,
  murderSlot = null,
  onChange,
}: Props) {
  const nRooms = c.map.rooms.length;
  return (
    <div className="timeline">
      <div className="timeline-head">
        <span>
          Layer: <strong>{c.map.rooms[room].name}</strong>
        </span>
        <span className="legend">
          <span className="mk here">●</span> was here <span className="mk not">✕</span> wasn't
          here · click to cycle
        </span>
      </div>
      <table>
        <thead>
          <tr>
            <th scope="col">Suspect</th>
            {c.slots.map((s) => (
              <th key={s.index} scope="col" className={murderSlot === s.index ? "murder" : ""}>
                {s.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {c.suspects.map((s) => (
            <tr key={s.id} className={selectedSuspect === s.id ? "row-selected" : ""}>
              <th scope="row">{s.name}</th>
              {c.slots.map((t) => {
                const mark = getMark(grid, room, s.id, t.index);
                const sum = cellSummary(grid, nRooms, s.id, t.index);
                const elsewhere = sum.room !== null && sum.room !== room;
                return (
                  <td key={t.index}>
                    <button
                      className={`cell ${mark} ${sum.conflict ? "conflict" : ""} ${
                        sum.deduced && sum.room === room ? "deduced" : ""
                      }`}
                      disabled={readOnly}
                      title={
                        sum.room !== null
                          ? `${s.name} at ${t.label}: ${c.map.rooms[sum.room].name}`
                          : `${s.name} at ${t.label}`
                      }
                      aria-label={`${s.name} ${t.label} ${mark}`}
                      onClick={() => onChange?.(cycleMark(grid, nRooms, room, s.id, t.index))}
                    >
                      <span className="sym">
                        {sum.deduced && sum.room === room ? "◌" : SYMBOL[mark]}
                      </span>
                      {elsewhere && (
                        <span className="elsewhere">{c.map.rooms[sum.room!].name}</span>
                      )}
                    </button>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
