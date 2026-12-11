import { describe, expect, it } from "vitest";
import { emptyBoard, hasLink, isPinned, movePin, pin, setNote, toggleLink, unpin } from "./board";

describe("evidence board", () => {
  it("pins once", () => {
    let b = pin(emptyBoard(), 3, 10, 10);
    b = pin(b, 3, 50, 50);
    expect(b.pins).toHaveLength(1);
    expect(isPinned(b, 3)).toBe(true);
  });

  it("links only pinned cards, normalised, toggling", () => {
    let b = pin(pin(emptyBoard(), 1), 2);
    expect(toggleLink(b, 1, 9)).toBe(b);
    expect(toggleLink(b, 1, 1)).toBe(b);
    b = toggleLink(b, 2, 1);
    expect(b.links).toEqual([[1, 2]]);
    expect(hasLink(b, 1, 2)).toBe(true);
    b = toggleLink(b, 1, 2);
    expect(b.links).toEqual([]);
  });

  it("unpinning removes its strings", () => {
    let b = pin(pin(pin(emptyBoard(), 1), 2), 3);
    b = toggleLink(toggleLink(b, 1, 2), 2, 3);
    b = unpin(b, 2);
    expect(b.links).toEqual([]);
    expect(b.pins.map((p) => p.clueId)).toEqual([1, 3]);
  });

  it("moves (clamped) and annotates", () => {
    let b = pin(emptyBoard(), 4);
    b = movePin(b, 4, -10, 30);
    expect(b.pins[0]).toMatchObject({ x: 0, y: 30 });
    b = setNote(b, 4, "lying?");
    expect(b.pins[0].note).toBe("lying?");
  });
});
