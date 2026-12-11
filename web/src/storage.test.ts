import { describe, expect, it } from "vitest";
import { emptyBoard } from "./board";
import { emptyGrid, setMark } from "./grid";
import { type KV, type Progress, clearProgress, lastCaseId, loadProgress, saveProgress } from "./storage";

class MemKV implements KV {
  data = new Map<string, string>();
  getItem(k: string) {
    return this.data.get(k) ?? null;
  }
  setItem(k: string, v: string) {
    this.data.set(k, v);
  }
  removeItem(k: string) {
    this.data.delete(k);
  }
}

const broken: KV = {
  getItem() {
    throw new Error("SecurityError");
  },
  setItem() {
    throw new Error("QuotaExceeded");
  },
  removeItem() {
    throw new Error("nope");
  },
};

const progress = (): Progress => ({
  caseId: "abc",
  seed: 7,
  difficulty: "easy",
  grid: setMark(emptyGrid(), 3, 1, 0, 0, "here"),
  board: emptyBoard(),
  hints: [],
  result: null,
  savedAt: 1,
});

describe("storage", () => {
  it("round-trips progress", () => {
    const kv = new MemKV();
    expect(saveProgress(progress(), kv)).toBe(true);
    expect(loadProgress("abc", kv)).toEqual(progress());
    expect(lastCaseId(kv)).toBe("abc");
    clearProgress("abc", kv);
    expect(loadProgress("abc", kv)).toBeNull();
  });

  it("survives a broken or missing store", () => {
    expect(saveProgress(progress(), broken)).toBe(false);
    expect(loadProgress("abc", broken)).toBeNull();
    expect(lastCaseId(broken)).toBeNull();
    expect(() => clearProgress("abc", broken)).not.toThrow();
    expect(saveProgress(progress(), null)).toBe(false);
    expect(loadProgress("abc", null)).toBeNull();
  });

  it("ignores corrupt data", () => {
    const kv = new MemKV();
    kv.setItem("casefile:v1:case:abc", "{not json");
    expect(loadProgress("abc", kv)).toBeNull();
    kv.setItem("casefile:v1:case:abc", "null");
    expect(loadProgress("abc", kv)).toBeNull();
  });
});
