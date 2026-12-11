# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (9, 1)
    box_right = (11, 1)
    bottom_on_table = (6, 2, 1)
    bottom_on_floor = (6, 1, 1)

    # Lift first so the box clears the near edge as the robot advances.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=bottom_on_table)
    append_mode(plan, left_ee=(), right_ee=())

    # Round the +Y edge with the right hand toward the table.
    walk(plan, 5)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 4)
    append_mode(plan, right_ee=())

    # Reach the far (+X) face before picking up the stationary box.
    walk(plan, 5)
    append_mode(plan, right_ee=(4, 1))
    append_mode(plan, right_ee=(), left_ee=box_right)
    append_mode(plan, right_ee=box_left)

    # Carry the box clear of the tabletop before lowering it to the floor.
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=bottom_on_floor)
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
