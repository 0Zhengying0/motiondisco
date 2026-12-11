# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    table_near_face = (6, 1)
    box_on_table = (6, 2, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    # Lift from the floor and carry the box within reach of the tabletop.
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=box_on_table)
    append_mode(plan, left_ee=(), right_ee=())

    # Brace both hands and use the near face for an intermediate foothold.
    append_mode(plan, left_ee=table_top, right_ee=table_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=table_near_face)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=table_top)

    # Reposition on top before taking the box's weight again.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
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