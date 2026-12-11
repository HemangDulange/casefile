/** Evidence board logic: pinned clue cards, string links and notes. Pure functions. */

export interface Pin {
  clueId: number;
  x: number;
  y: number;
  note: string;
}

export interface BoardState {
  pins: Pin[];
  links: [number, number][];
}

export const emptyBoard = (): BoardState => ({ pins: [], links: [] });

export const isPinned = (b: BoardState, clueId: number) => b.pins.some((p) => p.clueId === clueId);

export function pin(b: BoardState, clueId: number, x = 20, y = 20): BoardState {
  if (isPinned(b, clueId)) return b;
  return { ...b, pins: [...b.pins, { clueId, x, y, note: "" }] };
}

export function unpin(b: BoardState, clueId: number): BoardState {
  return {
    pins: b.pins.filter((p) => p.clueId !== clueId),
    links: b.links.filter(([a, c]) => a !== clueId && c !== clueId),
  };
}

export function movePin(b: BoardState, clueId: number, x: number, y: number): BoardState {
  return {
    ...b,
    pins: b.pins.map((p) =>
      p.clueId === clueId ? { ...p, x: Math.max(0, x), y: Math.max(0, y) } : p,
    ),
  };
}

export function setNote(b: BoardState, clueId: number, note: string): BoardState {
  return { ...b, pins: b.pins.map((p) => (p.clueId === clueId ? { ...p, note } : p)) };
}

const norm = (a: number, c: number): [number, number] => (a < c ? [a, c] : [c, a]);

export function hasLink(b: BoardState, a: number, c: number): boolean {
  const [x, y] = norm(a, c);
  return b.links.some(([p, q]) => p === x && q === y);
}

/** Add a string between two pinned cards, or remove it if it exists. */
export function toggleLink(b: BoardState, a: number, c: number): BoardState {
  if (a === c || !isPinned(b, a) || !isPinned(b, c)) return b;
  const [x, y] = norm(a, c);
  if (hasLink(b, x, y)) {
    return { ...b, links: b.links.filter(([p, q]) => !(p === x && q === y)) };
  }
  return { ...b, links: [...b.links, [x, y]] };
}
