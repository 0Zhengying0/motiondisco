# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Lift before advancing so the box can clear the near table edge.
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Round the negative-y edge with the table on the robot's left.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 2))
    walk(plan, 3)
    append_mode(plan, left_ee=())
    walk(plan, 3)
    append_mode(plan, left_ee=(4, 1))

    # From the far end, the robot's right hand faces the box's +y side.
    # Establish that contact while releasing the table with the left hand.
    append_mode(plan, left_ee=(), right_ee=(9, 1))
    append_mode(plan, left_ee=(11, 1))
    append_mode(plan, white_box=())

    # Give both feet room to back away before lowering the box to the floor.
    walk(plan, 4)
    append_mode(plan, white_box=(6, 1, 1))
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
