# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table = (2, 1)
    box_top = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)
    box_on_table = (6, 2, 1)

    # Reach the split stance with the right hand braced on the table.
    walk(plan, 2)
    append_mode(plan, right_ee=table)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table)

    # Unload the box before transferring the bracing hand to its right face.
    append_mode(plan, left_sole=())
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=box_on_table)

    # With the box supported, use the table brace to finish the climb.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=table)
    append_mode(plan, left_ee=())
    append_mode(plan, left_sole=table)
    append_mode(plan, right_ee=())

    # Adjust both feet independently of the parked box, then grasp and lift.
    walk(plan, 4)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 2)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
