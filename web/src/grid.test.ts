import { describe, expect, it } from "vitest";
import {
  cellSummary,
  conflicts,
  cycleMark,
  emptyGrid,
  getMark,
  gridFromPositions,
  markCount,
  nextMark,
  setMark,
} from "./grid";

describe("grid marks", () => {
  it("starts unknown", () => {
    expect(getMark(emptyGrid(), 0, 0, 0)).toBe("unknown");
  });

  it("cycles unknown -> here -> not -> unknown", () => {
    expect(nextMark("unknown")).toBe("here");
    expect(nextMark("here")).toBe("not");
    expect(nextMark("not")).toBe("unknown");
    let g = emptyGrid();
    g = cycleMark(g, 3, 1, 0, 2);
    expect(getMark(g, 1, 0, 2)).toBe("here");
    g = cycleMark(g, 3, 1, 0, 2);
    expect(getMark(g, 1, 0, 2)).toBe("not");
    g = cycleMark(g, 3, 1, 0, 2);
    expect(getMark(g, 1, 0, 2)).toBe("unknown");
  });

  it("is immutable", () => {
    const g = emptyGrid();
    const g2 = setMark(g, 3, 0, 0, 0, "here");
    expect(markCount(g)).toBe(0);
    expect(markCount(g2)).toBe(3);
  });

  it("marking here excludes the other rooms", () => {
    const g = setMark(emptyGrid(), 4, 2, 1, 5, "here");
    expect(getMark(g, 2, 1, 5)).toBe("here");
    for (const r of [0, 1, 3]) expect(getMark(g, r, 1, 5)).toBe("not");
    // other cells untouched
    expect(getMark(g, 0, 1, 4)).toBe("unknown");
    // moving "here" replaces the old one
    const g2 = setMark(g, 4, 0, 1, 5, "here");
    expect(getMark(g2, 2, 1, 5)).toBe("not");
    expect(cellSummary(g2, 4, 1, 5).room).toBe(0);
  });

  it("deduces the last remaining room", () => {
    let g = emptyGrid();
    for (const r of [0, 1, 3]) g = setMark(g, 4, r, 0, 0, "not");
    const s = cellSummary(g, 4, 0, 0);
    expect(s).toMatchObject({ room: 2, deduced: true, conflict: false });
  });

  it("flags conflicts when every room is excluded", () => {
    let g = emptyGrid();
    for (const r of [0, 1, 2]) g = setMark(g, 3, r, 1, 3, "not");
    expect(cellSummary(g, 3, 1, 3).conflict).toBe(true);
    expect(conflicts(g, 3, 2, 8)).toEqual([[1, 3]]);
  });

  it("builds a grid from a solution", () => {
    const g = gridFromPositions([[0, 1], [2, 2]], 3);
    expect(cellSummary(g, 3, 0, 1).room).toBe(1);
    expect(cellSummary(g, 3, 1, 0).room).toBe(2);
    expect(conflicts(g, 3, 2, 2)).toEqual([]);
  });
});
