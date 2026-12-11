from casefile.clues import CLUE_KINDS
from casefile.generator import build_case
from casefile.narrative import CLUE_TEMPLATES, apply_narrative, render_clue


def test_at_least_four_variants_per_clue_type():
    for key, variants in CLUE_TEMPLATES.items():
        assert len(variants) >= 4, key
        assert len(set(variants)) == len(variants), key
    covered = {k.split("_camera")[0].split("_witness")[0] for k in CLUE_TEMPLATES}
    covered |= {"time_of_death"}
    assert set(CLUE_KINDS) <= covered


def test_narrative_deterministic_and_complete():
    a, _ = build_case(21)
    b, _ = build_case(21)
    assert a.title == b.title and a.intro == b.intro
    assert [c.text for c in a.clues] == [c.text for c in b.clues]
    assert "Rainmouth City" in a.intro
    assert a.victim.name in a.intro
    assert all(s.bio for s in a.suspects)
    assert all(c.text and "{" not in c.text for c in a.clues)


def test_narrative_varies_between_seeds():
    titles = {build_case(s)[0].title for s in range(12)}
    intros = {build_case(s)[0].intro for s in range(6)}
    assert len(titles) > 3 and len(intros) == 6


def test_narrative_never_mentions_culprit_in_intro():
    for seed in range(15):
        case, _ = build_case(seed)
        assert case.suspects[case.truth.culprit].name not in case.intro
        assert case.suspects[case.truth.culprit].name not in case.title


def test_every_clue_kind_renders():
    # build a big pool and render all of them
    import random

    from casefile import GENERATOR_VERSION
    from casefile.cluegen import clue_pool
    from casefile.world import case_from_world, generate_world

    case = case_from_world(generate_world(3), GENERATOR_VERSION)
    pool = clue_pool(case, random.Random(3))
    rng = random.Random(0)
    kinds = set()
    for clue in pool:
        text = render_clue(clue, case, rng)
        assert text and "{" not in text
        kinds.add(clue.kind)
    assert len(kinds) >= 8
    assert apply_narrative(case.with_clues(pool)).clues[0].text
