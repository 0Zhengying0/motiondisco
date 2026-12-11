# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}
    hands_free = {"left_ee": (), "right_ee": ()}

    # Establish the grasp before lifting. Keep both hands on the box
    # until its bottom face has settled on the tabletop.
    append_mode(plan, **box_grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **hands_free)

    # Approach the +Y edge, then follow it with the table on the right.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 4)
    append_mode(plan, right_ee=())

    # Round the corner and touch the +X face to establish the far side.
    walk(plan, 4)
    append_mode(plan, right_ee=(4, 1))
    append_mode(plan, right_ee=())

    # Adjust the stance for pickup while the box still rests on the table.
    walk(plan, 2)
    append_mode(plan, **box_grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, **hands_free)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
