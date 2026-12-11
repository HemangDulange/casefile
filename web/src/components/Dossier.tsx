import type { PublicCase } from "../types";

interface Props {
  c: PublicCase;
  selectedSuspect: number | null;
  onSelectSuspect: (id: number | null) => void;
}

export function Dossier({ c, selectedSuspect, onSelectSuspect }: Props) {
  return (
    <div className="dossier">
      <section className="paper intro">
        <h2>Case summary</h2>
        <p>{c.intro}</p>
        <dl className="facts">
          <div>
            <dt>Victim</dt>
            <dd>
              {c.victim.name}, {c.victim.occupation}
            </dd>
          </div>
          <div>
            <dt>Body found</dt>
            <dd>{c.map.rooms[c.body_room].name}</dd>
          </div>
          <div>
            <dt>Window</dt>
            <dd>
              {c.slots[0].label} – {c.slots[c.slots.length - 1].label}
            </dd>
          </div>
          <div>
            <dt>Possible weapons</dt>
            <dd>{c.weapons.map((w) => w.name).join(", ")}</dd>
          </div>
        </dl>
      </section>

      <section className="paper rules">
        <h3>House rules</h3>
        <ul>
          <li>Each half hour, a person stays put or walks to an adjoining room.</li>
          <li>The killer had a motive, and was alone with the victim at the time of death.</li>
          <li>Each weapon was kept in its own room; the killer used the one at the scene.</li>
          <li>Cameras and staff never lie. Innocent suspects never lie. The killer might.</li>
        </ul>
      </section>

      <h3 className="section-title">Suspects</h3>
      <div className="suspect-grid">
        {c.suspects.map((s) => (
          <button
            key={s.id}
            className={`suspect-card ${selectedSuspect === s.id ? "selected" : ""}`}
            onClick={() => onSelectSuspect(selectedSuspect === s.id ? null : s.id)}
            aria-pressed={selectedSuspect === s.id}
          >
            <div className="mugshot" aria-hidden>
              {s.name
                .split(" ")
                .map((p) => p[0])
                .join("")}
            </div>
            <div className="suspect-body">
              <h4>{s.name}</h4>
              <p className="occupation">{s.occupation}</p>
              <p className="stats">
                {s.height_cm} cm · size {s.shoe_size} · {s.handedness}-handed
              </p>
              <p className="bio">{s.bio.split(". ").slice(1).join(". ")}</p>
              {s.motive && <span className="stamp">MOTIVE</span>}
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
