# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    short_table = (2, 1)

    # Stage the box and preserve the solved approach through mode 12.
    append_mode(plan, **box_grasp)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=())
    walk(plan, 2)

    # Transfer both hands to the tabletop while the box rests there.
    append_mode(plan, left_ee=short_table, right_ee=())
    append_mode(plan, right_ee=short_table)

    # Keep both palms planted during the change of foot support.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_table, right_sole=())
    append_mode(plan, right_sole=short_table)
    append_mode(plan, left_ee=(), right_ee=())

    # Establish a stance for pickup, then carry across the short tabletop.
    walk(plan, 2)
    append_mode(plan, **box_grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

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