/** Deterministic force-directed layout for the manor map (positions in [0, 1]). */

export interface Point {
  x: number;
  y: number;
}

export function layoutGraph(n: number, edges: [number, number][], iterations = 300): Point[] {
  if (n === 0) return [];
  // start on a circle so the result is deterministic
  const pts: Point[] = Array.from({ length: n }, (_, i) => ({
    x: 0.5 + 0.35 * Math.cos((2 * Math.PI * i) / n),
    y: 0.5 + 0.35 * Math.sin((2 * Math.PI * i) / n),
  }));
  const k = 0.9 / Math.sqrt(n);
  for (let it = 0; it < iterations; it++) {
    const temp = 0.08 * (1 - it / iterations) + 0.002;
    const disp = pts.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const dx = pts[i].x - pts[j].x;
        const dy = pts[i].y - pts[j].y;
        const d = Math.max(Math.hypot(dx, dy), 1e-3);
        const f = (k * k) / d;
        disp[i].x += (dx / d) * f;
        disp[i].y += (dy / d) * f;
        disp[j].x -= (dx / d) * f;
        disp[j].y -= (dy / d) * f;
      }
    }
    for (const [a, b] of edges) {
      const dx = pts[a].x - pts[b].x;
      const dy = pts[a].y - pts[b].y;
      const d = Math.max(Math.hypot(dx, dy), 1e-3);
      const f = (d * d) / k;
      disp[a].x -= (dx / d) * f;
      disp[a].y -= (dy / d) * f;
      disp[b].x += (dx / d) * f;
      disp[b].y += (dy / d) * f;
    }
    for (let i = 0; i < n; i++) {
      const d = Math.max(Math.hypot(disp[i].x, disp[i].y), 1e-9);
      const step = Math.min(d, temp);
      pts[i].x += (disp[i].x / d) * step;
      pts[i].y += (disp[i].y / d) * step;
    }
  }
  // normalise into [0.08, 0.92]
  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const sx = maxX - minX || 1;
  const sy = maxY - minY || 1;
  return pts.map((p) => ({
    x: n === 1 ? 0.5 : 0.08 + (0.84 * (p.x - minX)) / sx,
    y: n === 1 ? 0.5 : 0.08 + (0.84 * (p.y - minY)) / sy,
  }));
}

export interface Box {
  x: number; // centre
  y: number;
}

/**
 * Push apart axis-aligned boxes (given by centres) until none overlap, keeping them inside
 * the canvas. Deterministic; operates in pixel space.
 */
export function separateBoxes(
  centres: Box[],
  boxW: number,
  boxH: number,
  width: number,
  height: number,
  gap = 14,
  iterations = 400,
): Box[] {
  const pts = centres.map((p) => ({ ...p }));
  const clamp = (p: Box) => {
    p.x = Math.min(width - boxW / 2 - 4, Math.max(boxW / 2 + 4, p.x));
    p.y = Math.min(height - boxH / 2 - 4, Math.max(boxH / 2 + 4, p.y));
  };
  pts.forEach(clamp);
  for (let it = 0; it < iterations; it++) {
    let moved = false;
    for (let i = 0; i < pts.length; i++) {
      for (let j = i + 1; j < pts.length; j++) {
        const dx = pts[j].x - pts[i].x;
        const dy = pts[j].y - pts[i].y;
        const ox = boxW + gap - Math.abs(dx);
        const oy = boxH + gap - Math.abs(dy);
        if (ox > 0 && oy > 0) {
          moved = true;
          // resolve along the axis needing the smaller push
          if (ox / boxW < oy / boxH) {
            const s = (dx >= 0 ? 1 : -1) * (ox / 2 + 0.5);
            pts[i].x -= s;
            pts[j].x += s;
          } else {
            const s = (dy >= 0 ? 1 : -1) * (oy / 2 + 0.5);
            pts[i].y -= s;
            pts[j].y += s;
          }
          clamp(pts[i]);
          clamp(pts[j]);
        }
      }
    }
    if (!moved) break;
  }
  return pts;
}

export function overlaps(pts: Box[], boxW: number, boxH: number): number {
  let n = 0;
  for (let i = 0; i < pts.length; i++)
    for (let j = i + 1; j < pts.length; j++)
      if (Math.abs(pts[i].x - pts[j].x) < boxW && Math.abs(pts[i].y - pts[j].y) < boxH) n++;
  return n;
}
