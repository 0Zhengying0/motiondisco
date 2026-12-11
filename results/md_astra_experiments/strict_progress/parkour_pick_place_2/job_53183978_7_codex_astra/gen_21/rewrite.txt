# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)
    box_back = (18, 1)
    short_top = (2, 1)

    # Stage the load before either foot leaves the floor for the climb.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 2)
    append_mode(plan, left_ee=short_top, right_ee=short_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top)
    append_mode(plan, left_ee=(), right_ee=())

    # Both feet can reposition on the short top before and after pickup.
    walk(plan, 3)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))

    # Change grasps while the box rests, then push from the accessible back face.
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, right_ee=box_back)
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene