/** Timeline grid logic: suspects × time slots, one layer of marks per room. Pure functions. */

export type Mark = "unknown" | "here" | "not";

export interface GridState {
  /** key `${room}:${suspect}:${slot}` → mark (unknown marks are not stored) */
  marks: Record<string, Mark>;
}

export const emptyGrid = (): GridState => ({ marks: {} });

const key = (room: number, suspect: number, slot: number) => `${room}:${suspect}:${slot}`;

export function getMark(g: GridState, room: number, suspect: number, slot: number): Mark {
  return g.marks[key(room, suspect, slot)] ?? "unknown";
}

export function nextMark(m: Mark): Mark {
  return m === "unknown" ? "here" : m === "here" ? "not" : "unknown";
}

/**
 * Set a mark. Marking "here" also marks every other room "not" for that suspect and slot
 * (a person is in exactly one room), replacing any other "here".
 */
export function setMark(
  g: GridState,
  nRooms: number,
  room: number,
  suspect: number,
  slot: number,
  mark: Mark,
): GridState {
  const marks = { ...g.marks };
  if (mark === "unknown") delete marks[key(room, suspect, slot)];
  else marks[key(room, suspect, slot)] = mark;
  if (mark === "here") {
    for (let r = 0; r < nRooms; r++) {
      if (r !== room) marks[key(r, suspect, slot)] = "not";
    }
  }
  return { marks };
}

export function cycleMark(
  g: GridState,
  nRooms: number,
  room: number,
  suspect: number,
  slot: number,
): GridState {
  return setMark(g, nRooms, room, suspect, slot, nextMark(getMark(g, room, suspect, slot)));
}

export interface CellSummary {
  /** room known (marked here, or the only room not excluded), else null */
  room: number | null;
  excluded: number[];
  deduced: boolean;
  conflict: boolean;
}

export function cellSummary(
  g: GridState,
  nRooms: number,
  suspect: number,
  slot: number,
): CellSummary {
  const here: number[] = [];
  const excluded: number[] = [];
  for (let r = 0; r < nRooms; r++) {
    const m = getMark(g, r, suspect, slot);
    if (m === "here") here.push(r);
    else if (m === "not") excluded.push(r);
  }
  const conflict = here.length > 1 || excluded.length === nRooms;
  if (here.length === 1) return { room: here[0], excluded, deduced: false, conflict };
  if (!conflict && excluded.length === nRooms - 1) {
    const room = [...Array(nRooms).keys()].find((r) => !excluded.includes(r))!;
    return { room, excluded, deduced: true, conflict };
  }
  return { room: null, excluded, deduced: false, conflict };
}

export function conflicts(
  g: GridState,
  nRooms: number,
  nSuspects: number,
  nSlots: number,
): [number, number][] {
  const out: [number, number][] = [];
  for (let s = 0; s < nSuspects; s++) {
    for (let t = 0; t < nSlots; t++) {
      if (cellSummary(g, nRooms, s, t).conflict) out.push([s, t]);
    }
  }
  return out;
}

/** Count of non-unknown marks (for progress display). */
export function markCount(g: GridState): number {
  return Object.keys(g.marks).length;
}

/** Fill the grid from a full solution (used by the solution replay). */
export function gridFromPositions(positions: number[][], nRooms: number): GridState {
  let g = emptyGrid();
  positions.forEach((row, s) =>
    row.forEach((room, t) => {
      g = setMark(g, nRooms, room, s, t, "here");
    }),
  );
  return g;
}
