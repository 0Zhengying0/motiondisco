# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Stage the box and approach the final placement from the tall table's far edge."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    box_left = (15, 1)
    box_right = (17, 1)

    # Preserve the solved prefix through the six-step carry.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 4)
    append_mode(plan, right_ee=(3, 1), left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 6)

    # Free both hands, then use the tall table's +X face as a waypoint.
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)
    append_mode(plan, right_ee=(10, 1))
    append_mode(plan, right_ee=())

    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(contact[-1] == 1 for seq in plan.values() for contact in seq if contact)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene