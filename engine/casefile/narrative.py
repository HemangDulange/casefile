"""Template-based narrative layer (no LLM). Deterministic by case seed.

Uses its own RNG (seeded from the case seed) so prose never affects which clues are chosen.
Nothing written here depends on the ground truth: a culprit's lie reads exactly like an
innocent's true statement.
"""

from __future__ import annotations

import random

from .case import Case

TITLES = [
    "Death in the {room}",
    "The {weapon} Affair",
    "Last Call at {setting_title}",
    "Rain on {setting_title}",
    "The {victim_last} Ledger",
    "A Long Night at {setting_title}",
    "The {room} Murder",
    "Requiem for {victim_first} {victim_last}",
    "The Quiet in the {room}",
    "Blood and Rain at {setting_title}",
]

INTRO_OPENINGS = [
    "The rain hadn't stopped in Rainmouth City for nine days, and tonight it came down like it "
    "had a grudge.",
    "Rainmouth City never sleeps; it just lies awake listening to the rain on the harbour.",
    "Fog off the harbour, sirens down on Cannery Row, and rain — always rain — over Rainmouth "
    "City.",
    "Somewhere a saxophone was crying, and the gutters of Rainmouth City were crying with it.",
    "The streetlamps of Rainmouth City burned amber through the downpour like tired eyes.",
]

INTRO_CRIMES = [
    "At {setting}, {victim}, {victim_job}, was found dead in the {room}.",
    "{victim}, {victim_job}, never left {setting} tonight — the body turned up in the {room}.",
    "The party at {setting} ended when someone found {victim}, {victim_job}, cold in the {room}.",
    "Behind the locked gates of {setting}, {victim} — {victim_job} — lay dead in the {room}.",
]

INTRO_SETUPS = [
    "{n_cap} guests were in the house between 20:00 and 23:30, and every one of them has a story.",
    "Nobody left the grounds between 20:00 and 23:30. {n_cap} suspects. One of them is lying.",
    "The doors were locked from eight until half past eleven. {n_cap} people inside, and a killer "
    "among them.",
    "Between 20:00 and 23:30 the house held {n} suspects, a staff that sees everything, and a "
    "few cameras that see more.",
]

INTRO_CLOSINGS = [
    "The police called it a dead end. The Nightjar calls it a case.",
    "The masked detective the papers call the Nightjar was already on the roof.",
    "Somewhere above the gutters, the Nightjar pulled the mask down and started reading.",
    "The commissioner left the file on the windowsill, the way he always does for the Nightjar.",
]

BIO_LINES = [
    "Known around the docks for a sharp tongue and sharper suits.",
    "Arrived early, stayed late, and spoke to everyone.",
    "Keeps an umbrella and an opinion on everything.",
    "Has the kind of smile that never reaches the eyes.",
    "Old money, new debts.",
    "Says little, notices more.",
    "A regular in the society pages — for the wrong reasons lately.",
    "Shook hands with the victim at the door, by all accounts warmly.",
    "Smells faintly of rain and cigarette smoke.",
    "Was overheard arguing on the telephone in the hallway.",
]

NO_MOTIVE = [
    "No known reason to want the victim dead.",
    "Had nothing to gain from the death, as far as anyone can tell.",
    "By every account, got along with the victim.",
    "No motive the police could find.",
]

NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]

CLUE_TEMPLATES: dict[str, list[str]] = {
    "sighting_camera": [
        "CAMERA LOG — {room}, {time}: {who} passes under the lens.",
        "CAMERA LOG — The {room} camera has {who} on tape at {time}.",
        "CAMERA LOG — {time}. Frame 112 shows {who} standing in the {room}.",
        "CAMERA LOG — Grainy, but clear enough: {who}, the {room}, {time}.",
    ],
    "sighting_witness": [
        'WITNESS STATEMENT — {Witness}: "I saw {who} in the {room} at {time}, plain as day."',
        'WITNESS STATEMENT — {Witness}: "{who}? In the {room}. Must have been {time}."',
        'WITNESS STATEMENT — {Witness}: "At {time} I brought a tray to the {room}. {who} was '
        'there."',
        "WITNESS STATEMENT — {Witness} swears {who} was in the {room} at {time}.",
    ],
    "together": [
        'WITNESS STATEMENT — {Witness}: "At {time}, {a} and {b} were together. Same room, '
        'thick as thieves."',
        "WITNESS STATEMENT — {Witness} saw {a} with {b} at {time}, though can't recall which room.",
        'WITNESS STATEMENT — {Witness}: "I remember {a} and {b} side by side at {time}."',
        "WITNESS STATEMENT — At {time}, {witness} noticed {a} and {b} sharing a room.",
    ],
    "absence": [
        'WITNESS STATEMENT — {Witness}: "I was in the {room} at {time}. {who} wasn\'t."',
        "WITNESS STATEMENT — {Witness} is certain {who} was not in the {room} at {time}.",
        'WITNESS STATEMENT — {Witness}: "The {room} at {time}? No sign of {who}."',
        "WITNESS STATEMENT — {Witness} checked the {room} at {time}; {who} was not there.",
    ],
    "weapon_location": [
        "INVENTORY — The {weapon} was kept in the {room} all evening.",
        'WITNESS STATEMENT — The butler: "The {weapon}? That lives in the {room}, sir."',
        "INVENTORY — Household records place the {weapon} in the {room}.",
        "SCENE NOTE — Dust marks confirm the {weapon} sat in the {room} all night.",
    ],
    "time_of_death_range": [
        "FORENSIC REPORT — Time of death between {start} and {end}.",
        "FORENSIC REPORT — Body temperature puts the murder between {start} and {end}.",
        "FORENSIC REPORT — The coroner says no earlier than {start}, no later than {end}.",
        "FORENSIC REPORT — Lividity and a stopped wristwatch: between {start} and {end}.",
    ],
    "time_of_death_exact": [
        "FORENSIC REPORT — Time of death: {start}, give or take nothing.",
        "FORENSIC REPORT — The victim's watch stopped at {start} when it hit the floor.",
        "FORENSIC REPORT — The coroner is certain: {start}.",
        "FORENSIC REPORT — Every sign points to {start} exactly.",
    ],
    "handedness": [
        "FORENSIC REPORT — The angle of the blow says the killer is {hand}-handed.",
        "FORENSIC REPORT — Bruising pattern: a {hand}-handed attacker.",
        "FORENSIC REPORT — Whoever did this led with the {hand} hand.",
        "FORENSIC REPORT — The struggle marks point to a {hand}-handed killer.",
    ],
    "shoe_size": [
        "FORENSIC REPORT — A wet footprint by the body: size {size}.",
        "FORENSIC REPORT — Muddy prints on the carpet, size {size}, leading away from the body.",
        "SCENE NOTE — Rainwater footprint near the victim. Shoe size {size}.",
        "FORENSIC REPORT — The killer left a size {size} print in the spilled brandy.",
    ],
    "height": [
        "FORENSIC REPORT — Blow came from someone between {lo} and {hi} cm tall.",
        "FORENSIC REPORT — Reach and angle put the killer at {lo}–{hi} cm.",
        "SCENE NOTE — A smudge on the mirror suggests a killer {lo}–{hi} cm tall.",
        "FORENSIC REPORT — The killer stood between {lo} and {hi} cm.",
    ],
    "alibi_location": [
        'INTERROGATION — {who}: "I was in the {room} at {time}. Ask anyone."',
        'INTERROGATION — {who}: "{time}? The {room}. I never left it."',
        'INTERROGATION — {who}, lighting a cigarette: "The {room}, {time}. Next question."',
        'INTERROGATION — {who}: "At {time} I was in the {room}, minding my own business."',
    ],
    "alibi_companion": [
        'INTERROGATION — {who}: "At {time} I was with {other}. We were together the whole time."',
        'INTERROGATION — {who}: "Ask {other}. We were in the same room at {time}."',
        'INTERROGATION — {who}: "{time}? I was keeping {other} company."',
        'INTERROGATION — {who}, too quickly: "I was with {other} at {time}."',
    ],
}


def _template_key(clue) -> str:
    k = clue.kind
    if k == "sighting":
        return "sighting_camera" if clue.source == "camera" else "sighting_witness"
    if k == "time_of_death":
        return "time_of_death_exact" if clue.earliest == clue.latest else "time_of_death_range"
    return k


def render_clue(clue, case: Case, rng: random.Random) -> str:
    sus = case.suspects
    room_names = [r.name for r in case.map.rooms]
    slots = [s.label for s in case.slots]
    fields: dict[str, object] = {}
    if hasattr(clue, "suspect"):
        fields["who"] = sus[clue.suspect].name
    if hasattr(clue, "room"):
        fields["room"] = room_names[clue.room]
    if hasattr(clue, "slot"):
        fields["time"] = slots[clue.slot]
    if clue.kind == "together":
        fields.update(a=sus[clue.a].name, b=sus[clue.b].name)
    if clue.kind == "alibi_companion":
        fields["other"] = sus[clue.other].name
    if clue.kind == "weapon_location":
        fields["weapon"] = case.weapons[clue.weapon].name
    if clue.kind == "time_of_death":
        fields.update(start=slots[clue.earliest], end=slots[clue.latest])
    if clue.kind == "handedness":
        fields["hand"] = clue.hand
    if clue.kind == "shoe_size":
        fields["size"] = clue.size
    if clue.kind == "height":
        fields.update(lo=clue.min_cm, hi=clue.max_cm)
    witness = getattr(clue, "witness", None) or "a member of staff"
    fields["witness"] = witness
    fields["Witness"] = witness[0].upper() + witness[1:]
    template = rng.choice(CLUE_TEMPLATES[_template_key(clue)])
    return template.format(**fields)


def apply_narrative(case: Case) -> Case:
    rng = random.Random(f"narrative:{case.seed}")
    room = case.map.rooms[case.body_room].name
    setting = case.setting
    setting_title = setting[4:].strip() if setting.lower().startswith("the ") else setting
    first, _, last = case.victim.name.partition(" ")
    title = rng.choice(TITLES).format(
        room=room,
        weapon=rng.choice(case.weapons).name,
        setting_title=setting_title,
        victim_first=first,
        victim_last=last,
    )
    fmt = {
        "setting": setting,
        "victim": case.victim.name,
        "victim_job": "a " + case.victim.occupation
        if case.victim.occupation[0] not in "aeiou"
        else "an " + case.victim.occupation,
        "room": room,
        "n": NUMBER_WORDS[len(case.suspects)],
    }
    fmt["n_cap"] = str(fmt["n"]).capitalize()
    intro = " ".join(
        rng.choice(part).format(**fmt)
        for part in (INTRO_OPENINGS, INTRO_CRIMES, INTRO_SETUPS, INTRO_CLOSINGS)
    )
    suspects = []
    bio_lines = rng.sample(BIO_LINES, len(case.suspects))
    for s, line in zip(case.suspects, bio_lines, strict=True):
        motive = (
            f"Motive: {s.motive_text[0].upper()}{s.motive_text[1:]}."
            if s.motive and s.motive_text
            else rng.choice(NO_MOTIVE)
        )
        bio = f"{s.name}, {s.occupation}. {line} {motive}"
        suspects.append(s.model_copy(update={"bio": bio}))
    clues = [c.model_copy(update={"text": render_clue(c, case, rng)}) for c in case.clues]
    return case.model_copy(
        update={"title": title, "intro": intro, "suspects": suspects, "clues": clues}
    )
