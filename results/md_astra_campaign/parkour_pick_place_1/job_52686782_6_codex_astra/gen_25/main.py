# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release = {"left_ee": (), "right_ee": ()}
    box_on_floor = (6, 1, 1)
    box_sliding_on_floor = (6, 1, 2)
    box_on_tall_table = (6, 8, 1)

    # Each phase applies its contact changes, then takes its walking steps.
    phases = [
        (grasp, 0),
        ({"white_box": ()}, 12),
        ({"white_box": box_on_floor}, 0),
        (release, 0),
        ({"left_ee": (18, 1), "right_ee": (3, 2)}, 0),
        ({"white_box": box_sliding_on_floor}, 3),
        ({"right_ee": ()}, 5),

        # Continue pushing with the left hand before parking the box.
        ({}, 3),
        ({"white_box": box_on_floor, "left_ee": ()}, 0),

        # Reach the tall table's -X face, then transfer each hand to the box.
        ({"right_ee": (12, 1)}, 0),
        ({"left_ee": grasp["left_ee"]}, 0),
        ({"right_ee": ()}, 0),
        ({"right_ee": grasp["right_ee"]}, 0),

        ({"white_box": ()}, 3),
        ({"white_box": box_on_tall_table}, 0),
        (release, 0),
    ]

    for contacts, steps in phases:
        if contacts:
            append_mode(plan, **contacts)
        if steps:
            walk(plan, steps)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene