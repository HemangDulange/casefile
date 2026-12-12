import { describe, expect, it } from "vitest";
import { layoutGraph, overlaps, separateBoxes } from "./layout";

describe("map layout", () => {
  it("is deterministic and inside the unit box", () => {
    const edges: [number, number][] = [[0, 1], [1, 2], [2, 3], [3, 0], [1, 4], [4, 5]];
    const a = layoutGraph(6, edges);
    const b = layoutGraph(6, edges);
    expect(a).toEqual(b);
    expect(a).toHaveLength(6);
    for (const p of a) {
      expect(p.x).toBeGreaterThanOrEqual(0);
      expect(p.x).toBeLessThanOrEqual(1);
      expect(p.y).toBeGreaterThanOrEqual(0);
      expect(p.y).toBeLessThanOrEqual(1);
    }
  });

  it("keeps rooms apart", () => {
    const pts = layoutGraph(8, [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7]]);
    for (let i = 0; i < pts.length; i++)
      for (let j = i + 1; j < pts.length; j++)
        expect(Math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y)).toBeGreaterThan(0.05);
  });

  it("handles tiny graphs", () => {
    expect(layoutGraph(0, [])).toEqual([]);
    expect(layoutGraph(1, [])).toEqual([{ x: 0.5, y: 0.5 }]);
  });
});

describe("box separation", () => {
  it("removes overlaps and stays in bounds", () => {
    const centres = [
      { x: 300, y: 200 },
      { x: 310, y: 205 },
      { x: 320, y: 190 },
      { x: 50, y: 50 },
      { x: 60, y: 60 },
    ];
    const out = separateBoxes(centres, 132, 40, 640, 380);
    expect(overlaps(out, 132, 40)).toBe(0);
    for (const p of out) {
      expect(p.x).toBeGreaterThanOrEqual(66);
      expect(p.x).toBeLessThanOrEqual(640 - 66);
      expect(p.y).toBeGreaterThanOrEqual(20);
      expect(p.y).toBeLessThanOrEqual(380 - 20);
    }
    expect(separateBoxes(centres, 132, 40, 640, 380)).toEqual(out);
  });

  it("separates every generated map size", () => {
    for (let n = 6; n <= 10; n++) {
      const edges: [number, number][] = [];
      for (let i = 1; i < n; i++) edges.push([i - 1, i], [0, i]);
      const pts = layoutGraph(n, edges).map((p) => ({
        x: 72 + p.x * 496,
        y: 26 + p.y * 328,
      }));
      expect(overlaps(separateBoxes(pts, 132, 40, 640, 380), 132, 40)).toBe(0);
    }
  });
});
