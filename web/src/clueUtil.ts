import type { Clue } from "./types";

const FORENSIC = new Set(["time_of_death", "handedness", "shoe_size", "height"]);

export function suspectsIn(clue: Clue): number[] {
  return [clue.suspect, clue.a, clue.b, clue.other].filter((x): x is number => x !== undefined);
}

/** Rooms a clue is "tied to" on the map. Forensic clues belong to the crime scene. */
export function roomsOf(clue: Clue, bodyRoom: number): number[] {
  if (clue.room !== undefined) return [clue.room];
  if (FORENSIC.has(clue.kind)) return [bodyRoom];
  return [];
}

export function mentionsSuspect(clue: Clue, suspect: number | null): boolean {
  return suspect !== null && suspectsIn(clue).includes(suspect);
}

export function clueCategory(clue: Clue): string {
  if (FORENSIC.has(clue.kind)) return "forensic";
  if (clue.kind.startsWith("alibi")) return "interrogation";
  if (clue.kind === "weapon_location") return "inventory";
  if (clue.kind === "sighting" && clue.source === "camera") return "camera";
  return "witness";
}
