# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    tabletop = (2, 1)
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}
    box_parked = (6, 2, 1)
    box_sliding = (6, 2, 2)

    # Choose a floor stance that permits both the low grasp and the edge placement.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=box_parked)

    # Move the box farther onto the tabletop while its weight is supported.
    append_mode(plan, white_box=box_sliding)
    walk(plan, 2)
    append_mode(plan, white_box=box_parked)

    # Establish the first palm brace before releasing the second side grip.
    for hand in ("right_ee", "left_ee"):
        append_mode(plan, **{hand: ()})
        append_mode(plan, **{hand: tabletop})

    for foot in ("right_sole", "left_sole"):
        append_mode(plan, **{foot: ()})
        append_mode(plan, **{foot: tabletop})

    # Transfer weight to the feet, then align the stance for the final lift.
    append_mode(plan, left_ee=())
    append_mode(plan, right_ee=())
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene