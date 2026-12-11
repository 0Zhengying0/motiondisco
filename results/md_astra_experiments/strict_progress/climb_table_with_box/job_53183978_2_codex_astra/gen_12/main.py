# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    box_top = (8, 1)
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}

    # Retain the double-support stance between the two approach segments.
    walk(plan, 2)
    walk(plan, 2)
    append_mode(plan, left_ee=table_top, right_ee=table_top)

    # Step up via the box while its bottom remains planted on the floor.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)

    # Transfer one hand at a time from the table to the box.
    for hand, face in grasp.items():
        append_mode(plan, **{hand: ()})
        append_mode(plan, **{hand: face})

    append_mode(plan, left_sole=())
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=table_top)

    # Let the table carry the box during the final stance adjustment.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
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