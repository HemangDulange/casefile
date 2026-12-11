"""Tiny hand-built cases for solver tests."""

from casefile.case import Case
from casefile.model import GroundTruth, Map, Room, Suspect, Victim, Weapon


def tiny_case(clues=(), truth=None) -> Case:
    """Line map Hall(0) - Library(1) - Study(2); body found in the Study.

    Suspects: 0 Ada (motive), 1 Basil (motive), 2 Cora (no motive).
    Weapons: 0 Knife, 1 Rope.
    """
    game_map = Map(
        rooms=[Room(id=0, name="Hall"), Room(id=1, name="Library"), Room(id=2, name="Study")],
        edges=[(0, 1), (1, 2)],
    )
    suspects = [
        Suspect(
            id=0,
            name="Ada Quill",
            occupation="pianist",
            height_cm=170,
            shoe_size=39,
            handedness="left",
            motive=True,
        ),
        Suspect(
            id=1,
            name="Basil Stroud",
            occupation="solicitor",
            height_cm=182,
            shoe_size=44,
            handedness="right",
            motive=True,
        ),
        Suspect(
            id=2,
            name="Cora Vance",
            occupation="maid",
            height_cm=160,
            shoe_size=37,
            handedness="right",
            motive=False,
        ),
    ]
    return Case(
        seed=0,
        generator_version="test",
        setting="Test Manor",
        map=game_map,
        suspects=suspects,
        weapons=[Weapon(id=0, name="Knife"), Weapon(id=1, name="Rope")],
        victim=Victim(name="Victor Hale", occupation="banker"),
        body_room=2,
        clues=list(clues),
        truth=truth,
    )


def tiny_truth() -> GroundTruth:
    # Ada walks Hall -> Library -> Study and kills at slot 3; Basil stays in Hall; Cora in Library
    return GroundTruth(
        positions=[
            [0, 0, 1, 2, 2, 1, 1, 0],
            [0, 0, 0, 0, 0, 0, 0, 0],
            [1, 1, 1, 1, 1, 1, 1, 1],
        ],
        weapon_rooms=[2, 0],
        culprit=0,
        weapon=0,
        murder_room=2,
        murder_slot=3,
    )
