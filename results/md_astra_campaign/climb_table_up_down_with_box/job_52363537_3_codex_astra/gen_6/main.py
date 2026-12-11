# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    floor = (1, 1)
    box_on_floor = (6, 1, 1)
    box_on_table = (6, 2, 1)
    box_sliding_on_table = (6, 2, 2)
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}

    # Preserve the solved approach through the first right-foot lift.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=box_on_table)
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    append_mode(plan, right_sole=())

    # Finish the step in double support before reaching for the box.
    append_mode(plan, right_sole=floor, right_ee=())
    append_mode(plan, right_ee=(12, 1))

    # Push from the -X face while the tabletop carries the box's weight.
    append_mode(plan, white_box=box_sliding_on_table)
    walk(plan, 4)
    append_mode(plan, white_box=box_on_table)
    append_mode(plan, right_ee=())

    # Walk around the far corner with both hands free, then lift and lower.
    walk(plan, 5)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=box_on_floor)
    append_mode(plan, left_ee=(), right_ee=())
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
