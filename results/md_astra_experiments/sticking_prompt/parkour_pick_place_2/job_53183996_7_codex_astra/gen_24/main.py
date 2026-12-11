# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    short_top = (2, 1)
    grasp_box = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release_hands = {"left_ee": (), "right_ee": ()}
    lift_box = {"white_box": ()}
    stage_box = {"white_box": (6, 2, 1)}

    # Each integer is a walking step count. Each mapping changes one mode.
    pickup = (
        grasp_box,
        lift_box,
        3,
        stage_box,
        release_hands,
    )

    reposition_box = (
        4,
        {"right_ee": (3, 1)},
        {"right_ee": (), "left_ee": (15, 1)},
        {"right_ee": (17, 1)},
        lift_box,
        5,
        stage_box,
        release_hands,
    )

    climb = (
        {"left_ee": short_top, "right_ee": short_top},
        {"right_sole": ()},
        {"right_sole": short_top},
        {"left_sole": ()},
        {"left_sole": short_top},
        2,  # Reposition both feet while the hands still brace the robot.
        release_hands,
    )

    transfer = (
        2,
        grasp_box,
        lift_box,
        3,
        {"white_box": (6, 8, 1)},
        release_hands,
    )

    for phase in (pickup, reposition_box, climb, transfer):
        for action in phase:
            if isinstance(action, int):
                walk(plan, action)
            else:
                append_mode(plan, **action)

    assert all(
        contact[-1] == 1
        for seq in plan.values()
        for contact in seq
        if contact
    )
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene