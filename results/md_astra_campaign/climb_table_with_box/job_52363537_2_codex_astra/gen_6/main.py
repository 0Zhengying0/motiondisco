# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    box_top = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    # Approach in double support before reaching for the table edge.
    walk(plan, 2)
    append_mode(plan, right_ee=table_top)

    # Use the box under the left foot to divide the climb into two rises.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)

    # Establish the low grasp while both feet still have support.
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)

    # Unload the lid before breaking the box's floor contact.
    append_mode(plan, left_sole=())
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=table_top)

    # Let the leading foot settle into the final carrying stance.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
