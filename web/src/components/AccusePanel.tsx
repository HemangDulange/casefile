import { useEffect, useState } from "react";
import { gridFromPositions } from "../grid";
import type { AccuseResult, PublicCase, Solution } from "../types";
import { TimelineGrid } from "./TimelineGrid";

interface Props {
  c: PublicCase;
  result: AccuseResult | null;
  solution: Solution | null;
  busy: boolean;
  onAccuse: (culprit: number, weapon: number) => void;
}

export function AccusePanel({ c, result, solution, busy, onAccuse }: Props) {
  const [culprit, setCulprit] = useState<number | null>(null);
  const [weapon, setWeapon] = useState<number | null>(null);
  const [shown, setShown] = useState(0);
  const [playing, setPlaying] = useState(false);
  const steps = solution?.walkthrough ?? [];

  useEffect(() => {
    if (!playing) return;
    if (shown >= steps.length) {
      setPlaying(false);
      return;
    }
    const t = setTimeout(() => setShown((n) => n + 1), 900);
    return () => clearTimeout(t);
  }, [playing, shown, steps.length]);

  if (!result) {
    return (
      <div className="accuse">
        <section className="paper">
          <h2>Name the killer</h2>
          <p className="muted">
            One accusation. No take-backs. The current maximum is <b>{c.max_score}</b> points.
          </p>
          <h3>Who?</h3>
          <div className="choice-row">
            {c.suspects.map((s) => (
              <button
                key={s.id}
                className={`choice ${culprit === s.id ? "on" : ""}`}
                onClick={() => setCulprit(s.id)}
              >
                {s.name}
              </button>
            ))}
          </div>
          <h3>With what?</h3>
          <div className="choice-row">
            {c.weapons.map((w) => (
              <button
                key={w.id}
                className={`choice ${weapon === w.id ? "on" : ""}`}
                onClick={() => setWeapon(w.id)}
              >
                {w.name}
              </button>
            ))}
          </div>
          <button
            className="accuse-btn"
            disabled={busy || culprit === null || weapon === null}
            onClick={() => culprit !== null && weapon !== null && onAccuse(culprit, weapon)}
          >
            {culprit !== null && weapon !== null
              ? `Accuse ${c.suspects[culprit].name} with the ${c.weapons[weapon].name}`
              : "Make the accusation"}
          </button>
        </section>
      </div>
    );
  }

  return (
    <div className="accuse">
      <section className={`paper verdict ${result.correct ? "win" : "lose"}`}>
        <span className="verdict-stamp">{result.correct ? "CASE CLOSED" : "WRONG MAN"}</span>
        <p>
          {result.correct
            ? "The cuffs click shut. Rainmouth sleeps a little easier tonight."
            : result.culprit_correct
              ? "Right killer, wrong weapon. The case holds — barely."
              : "The real killer walks out into the rain."}
        </p>
        <p className="score">
          Score <b>{result.score}</b> / {result.max_score} · hints used {result.hints_used}
        </p>
        {solution && (
          <p>
            It was <b>{c.suspects[solution.culprit].name}</b> with the{" "}
            <b>{c.weapons[solution.weapon].name}</b>, in the{" "}
            {c.map.rooms[solution.murder_room].name} at {c.slots[solution.murder_slot].label}.
          </p>
        )}
      </section>

      {solution && (
        <section className="paper replay">
          <div className="replay-head">
            <h2>How it unravels</h2>
            <div className="replay-controls">
              <button onClick={() => setShown((n) => Math.min(steps.length, n + 1))}>
                Next step
              </button>
              <button
                onClick={() => {
                  if (shown >= steps.length) setShown(0);
                  setPlaying(true);
                }}
              >
                {playing ? "Playing…" : "Replay"}
              </button>
              <button onClick={() => setShown(steps.length)}>Show all</button>
            </div>
          </div>
          <ol className="steps">
            {steps.slice(0, shown).map((s) => (
              <li key={s.index} className={`step rule-${s.rule} depth-${s.split_depth}`}>
                <span className="rule">{s.rule.replace("_", " ")}</span> {s.text}
              </li>
            ))}
          </ol>
          {shown === 0 && <p className="muted">Press “Next step” or “Replay”.</p>}
          <h3>Where everyone really was</h3>
          <TimelineGrid
            c={c}
            grid={gridFromPositions(solution.positions, c.map.rooms.length)}
            room={solution.murder_room}
            selectedSuspect={solution.culprit}
            murderSlot={solution.murder_slot}
            readOnly
          />
        </section>
      )}
    </div>
  );
}
