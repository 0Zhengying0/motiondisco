# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_front = (16, 1)
    box_right = (17, 1)
    box_back = (18, 1)
    on_short = (6, 2, 1)
    on_tall = (6, 8, 1)

    # Preserve the solved prefix through the second short-table placement.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 10)
    append_mode(plan, white_box=on_short)
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 5)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 2)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=on_short)

    # Facing -Y, the robot's left hand aligns with +X and its right with -X.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    append_mode(plan, left_ee=box_front, right_ee=box_back)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=on_tall)

    # Let the table carry the load while one palm pushes the box inward.
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=box_left, white_box=(6, 8, 2))
    append_mode(plan, left_ee=(), white_box=on_tall)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene