# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    box_left = (15, 1)
    box_right = (17, 1)
    short_top = (6, 2, 1)
    tall_top = (6, 8, 1)

    # Preserve the pickup and carry that solved through mode 25.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=short_top)
    append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 4)
    append_mode(plan, right_ee=(3, 1), left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 6)

    # Rest the load before moving into position beside the tall table.
    append_mode(plan, white_box=short_top)
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 3)
    append_mode(plan, left_ee=(9, 1))

    # From positive y, the box's +x face is on the robot's left.
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(16, 1))
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=tall_top)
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
