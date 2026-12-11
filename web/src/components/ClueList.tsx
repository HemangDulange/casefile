import { clueCategory, mentionsSuspect, roomsOf } from "../clueUtil";
import type { Clue, PublicCase } from "../types";

export type ClueFilter = "all" | "room" | "suspect";

interface Props {
  c: PublicCase;
  filter: ClueFilter;
  onFilter: (f: ClueFilter) => void;
  selectedRoom: number;
  selectedSuspect: number | null;
  detectiveMode: boolean;
  pinned: (id: number) => boolean;
  onPin: (id: number) => void;
}

export function ClueCardBody({ clue }: { clue: Clue }) {
  const [label, ...rest] = clue.text.split(" — ");
  return (
    <>
      <span className={`clue-tag tag-${clueCategory(clue)}`}>
        #{clue.id} {label}
      </span>
      <p className="clue-text">{rest.join(" — ") || clue.text}</p>
    </>
  );
}

export function ClueList({
  c,
  filter,
  onFilter,
  selectedRoom,
  selectedSuspect,
  detectiveMode,
  pinned,
  onPin,
}: Props) {
  const visible = c.clues.filter((clue) => {
    if (filter === "room") return roomsOf(clue, c.body_room).includes(selectedRoom);
    if (filter === "suspect") return mentionsSuspect(clue, selectedSuspect);
    return true;
  });
  return (
    <aside className="clues">
      <div className="clues-head">
        <h2>Evidence</h2>
        <div className="filters" role="tablist">
          {(["all", "room", "suspect"] as const).map((f) => (
            <button
              key={f}
              role="tab"
              aria-selected={filter === f}
              className={filter === f ? "on" : ""}
              disabled={f === "suspect" && selectedSuspect === null}
              onClick={() => onFilter(f)}
            >
              {f === "all"
                ? `All (${c.clues.length})`
                : f === "room"
                  ? c.map.rooms[selectedRoom].name
                  : selectedSuspect !== null
                    ? c.suspects[selectedSuspect].name.split(" ")[0]
                    : "Suspect"}
            </button>
          ))}
        </div>
      </div>
      {visible.length === 0 && <p className="muted">No evidence ties to this yet.</p>}
      <ol className="clue-list">
        {visible.map((clue) => {
          const lit = detectiveMode && mentionsSuspect(clue, selectedSuspect);
          const dim = detectiveMode && selectedSuspect !== null && !lit;
          return (
            <li key={clue.id} className={`clue ${lit ? "lit" : ""} ${dim ? "dim" : ""}`}>
              <ClueCardBody clue={clue} />
              <button
                className="pin-btn"
                onClick={() => onPin(clue.id)}
                disabled={pinned(clue.id)}
                title="Pin to the evidence board"
              >
                {pinned(clue.id) ? "Pinned" : "Pin"}
              </button>
            </li>
          );
        })}
      </ol>
    </aside>
  );
}
