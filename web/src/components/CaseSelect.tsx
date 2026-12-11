import { useState } from "react";
import type { Difficulty } from "../types";

interface Props {
  busy: boolean;
  error: string | null;
  resumeTitle: string | null;
  onNew: (opts: { seed?: number; difficulty?: Difficulty }) => void;
  onResume: () => void;
}

const LEVELS: { id: Difficulty; label: string; blurb: string }[] = [
  { id: "easy", label: "Easy", blurb: "Follow the facts. Pure elimination." },
  { id: "medium", label: "Medium", blurb: "One leap of logic: suppose, then refute." },
  { id: "hard", label: "Hard", blurb: "Nested what-ifs, or a liar to unmask." },
];

export function CaseSelect({ busy, error, resumeTitle, onNew, onResume }: Props) {
  const [seed, setSeed] = useState("");
  const seedNum = Number(seed);
  const seedValid = seed !== "" && Number.isInteger(seedNum) && seedNum >= 0 && seedNum < 2 ** 31;

  return (
    <div className="select-screen">
      <div className="rain" aria-hidden />
      <header className="select-hero">
        <p className="kicker">Rainmouth City Police — Unsolved Files</p>
        <h1 className="logo">CASEFILE</h1>
        <p className="tagline">
          Every case has exactly one answer. A machine proved it. Now you prove it.
        </p>
      </header>

      <section className="select-panel">
        <h2>Open a new case</h2>
        <div className="level-row">
          {LEVELS.map((l) => (
            <button
              key={l.id}
              className={`level level-${l.id}`}
              disabled={busy}
              onClick={() => onNew({ difficulty: l.id })}
            >
              <span className="level-name">{l.label}</span>
              <span className="level-blurb">{l.blurb}</span>
            </button>
          ))}
        </div>

        <form
          className="seed-form"
          onSubmit={(e) => {
            e.preventDefault();
            if (seedValid) onNew({ seed: seedNum });
          }}
        >
          <label htmlFor="seed">Case number</label>
          <input
            id="seed"
            inputMode="numeric"
            placeholder="e.g. 1947"
            value={seed}
            onChange={(e) => setSeed(e.target.value.trim())}
          />
          <button type="submit" disabled={busy || !seedValid}>
            Pull the file
          </button>
        </form>

        {resumeTitle && (
          <button className="resume" disabled={busy} onClick={onResume}>
            Resume: <em>{resumeTitle}</em>
          </button>
        )}

        {busy && <p className="status">Pulling the file from the archive…</p>}
        {error && <p className="error">{error}</p>}
      </section>
    </div>
  );
}
