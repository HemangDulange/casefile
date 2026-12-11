import { describe, expect, it } from "vitest";
import { clueCategory, mentionsSuspect, roomsOf, suspectsIn } from "./clueUtil";
import type { Clue } from "./types";

const c = (x: Partial<Clue>): Clue => ({ id: 1, kind: "sighting", text: "", ...x });

describe("clue helpers", () => {
  it("finds suspects", () => {
    expect(suspectsIn(c({ kind: "together", a: 1, b: 3 }))).toEqual([1, 3]);
    expect(suspectsIn(c({ kind: "alibi_companion", suspect: 2, other: 0 }))).toEqual([2, 0]);
    expect(mentionsSuspect(c({ suspect: 4 }), 4)).toBe(true);
    expect(mentionsSuspect(c({ suspect: 4 }), null)).toBe(false);
  });

  it("ties clues to rooms", () => {
    expect(roomsOf(c({ room: 3 }), 0)).toEqual([3]);
    expect(roomsOf(c({ kind: "shoe_size", size: 42 }), 5)).toEqual([5]);
    expect(roomsOf(c({ kind: "together", a: 0, b: 1 }), 5)).toEqual([]);
  });

  it("categorises", () => {
    expect(clueCategory(c({ source: "camera" }))).toBe("camera");
    expect(clueCategory(c({ kind: "height" }))).toBe("forensic");
    expect(clueCategory(c({ kind: "alibi_location" }))).toBe("interrogation");
    expect(clueCategory(c({ kind: "weapon_location" }))).toBe("inventory");
    expect(clueCategory(c({ kind: "absence" }))).toBe("witness");
  });
});
