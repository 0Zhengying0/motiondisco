# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    tabletop = (2, 1)
    box_top = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    walk(plan, 2)
    append_mode(plan, right_ee=tabletop)
    append_mode(plan, left_ee=box_left)

    # Keep the box planted while it carries the left foot.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tabletop)

    # Complete the grasp while both feet still have support.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, left_sole=())
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=tabletop)

    # Allow both feet to settle farther onto the table with the box held.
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
