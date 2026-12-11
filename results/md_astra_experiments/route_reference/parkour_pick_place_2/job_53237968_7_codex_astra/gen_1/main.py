# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    low_top = (2, 1)
    low_side = (3, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # Carry the box to the low table and let it take the load.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the positive-y edge. Use the side brace through the
    # right-foot swing, then reach the top during the last floor step.
    walk(plan, 5)
    append_mode(plan, right_ee=low_side)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor, left_sole=(), right_ee=())
    append_mode(plan, left_sole=floor, right_sole=(), left_ee=low_top)
    append_mode(plan, right_sole=floor, right_ee=low_top)

    # Keep both palms planted. Establish split-height double support
    # before lifting the trailing foot off the floor.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=low_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=low_top)

    # Reposition around the staged box before either hand takes hold.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, white_box=())

    # Walk toward the tall table while staying on the low tabletop.
    walk(plan, 2)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(c[-1] == 1 for seq in plan.values() for c in seq if c)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
