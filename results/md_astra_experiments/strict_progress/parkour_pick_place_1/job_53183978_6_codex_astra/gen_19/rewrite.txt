# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    box_left = (15, 1)
    box_right = (17, 1)

    # Establish each palm contact while the floor still supports the box.
    walk(plan, 2)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())

    # Transfer the load to the short table before freeing the right hand.
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, right_ee=(), white_box=(6, 2, 2))

    # Guide the box with the left palm while walking along the +Y side.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 4)

    # Park the box so both feet can reposition independently of the grasp.
    append_mode(plan, white_box=(6, 2, 1), left_ee=(), right_ee=())
    walk(plan, 4)
    append_mode(plan, left_ee=box_left, right_ee=box_right)

    # Keep both palms on the box until its bottom rests on the tall table.
    append_mode(plan, white_box=())
    walk(plan, 6)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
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