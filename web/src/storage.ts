/** localStorage persistence. Every access is wrapped: storage can be missing, full or blocked. */

import type { BoardState } from "./board";
import type { GridState } from "./grid";
import type { AccuseResult, Difficulty, WalkthroughStep } from "./types";

export interface Progress {
  caseId: string;
  seed: number;
  difficulty: Difficulty | null;
  grid: GridState;
  board: BoardState;
  hints: WalkthroughStep[];
  result: AccuseResult | null;
  savedAt: number;
}

const PREFIX = "casefile:v1:";
const LAST = `${PREFIX}last`;

export interface KV {
  getItem(k: string): string | null;
  setItem(k: string, v: string): void;
  removeItem(k: string): void;
}

function defaultStore(): KV | null {
  try {
    return typeof localStorage === "undefined" ? null : localStorage;
  } catch {
    return null;
  }
}

export function saveProgress(p: Progress, store: KV | null = defaultStore()): boolean {
  if (!store) return false;
  try {
    store.setItem(`${PREFIX}case:${p.caseId}`, JSON.stringify(p));
    store.setItem(LAST, p.caseId);
    return true;
  } catch {
    return false;
  }
}

export function loadProgress(caseId: string, store: KV | null = defaultStore()): Progress | null {
  if (!store) return null;
  try {
    const raw = store.getItem(`${PREFIX}case:${caseId}`);
    if (!raw) return null;
    const p = JSON.parse(raw) as Progress;
    if (!p || typeof p !== "object" || !p.grid || !p.board) return null;
    return p;
  } catch {
    return null;
  }
}

export function lastCaseId(store: KV | null = defaultStore()): string | null {
  if (!store) return null;
  try {
    return store.getItem(LAST);
  } catch {
    return null;
  }
}

export function clearProgress(caseId: string, store: KV | null = defaultStore()): void {
  if (!store) return;
  try {
    store.removeItem(`${PREFIX}case:${caseId}`);
  } catch {
    /* ignore */
  }
}
