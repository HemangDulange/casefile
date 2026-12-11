export type Difficulty = "easy" | "medium" | "hard";

export interface Room {
  id: number;
  name: string;
}

export interface GameMap {
  rooms: Room[];
  edges: [number, number][];
}

export interface TimeSlot {
  index: number;
  label: string;
}

export interface Suspect {
  id: number;
  name: string;
  occupation: string;
  height_cm: number;
  shoe_size: number;
  handedness: "left" | "right";
  motive: boolean;
  motive_text: string | null;
  bio: string;
}

export interface Weapon {
  id: number;
  name: string;
}

export interface Victim {
  name: string;
  occupation: string;
}

export interface Clue {
  id: number;
  kind: string;
  text: string;
  suspect?: number;
  a?: number;
  b?: number;
  other?: number;
  room?: number;
  slot?: number;
  weapon?: number;
  earliest?: number;
  latest?: number;
  source?: string;
  witness?: string | null;
  hand?: string;
  size?: number;
  min_cm?: number;
  max_cm?: number;
}

export interface PublicCase {
  id: string;
  seed: number;
  generator_version: string;
  title: string;
  intro: string;
  setting: string;
  difficulty: Difficulty | null;
  map: GameMap;
  slots: TimeSlot[];
  suspects: Suspect[];
  weapons: Weapon[];
  victim: Victim;
  body_room: number;
  clues: Clue[];
  hints_used: number;
  hints_available: number;
  accused: boolean;
  max_score: number;
}

export interface WalkthroughStep {
  index: number;
  rule: string;
  text: string;
  split_depth: number;
}

export interface AccuseResult {
  correct: boolean;
  culprit_correct: boolean;
  weapon_correct: boolean;
  score: number;
  max_score: number;
  hints_used: number;
}

export interface HintResult {
  hint: WalkthroughStep;
  hints_used: number;
  hints_remaining: number;
  max_score: number;
}

export interface Solution {
  culprit: number;
  weapon: number;
  murder_room: number;
  murder_slot: number;
  positions: number[][];
  weapon_rooms: number[];
  walkthrough: WalkthroughStep[];
  your_accusation: { culprit: number; weapon: number };
  score: number;
}
