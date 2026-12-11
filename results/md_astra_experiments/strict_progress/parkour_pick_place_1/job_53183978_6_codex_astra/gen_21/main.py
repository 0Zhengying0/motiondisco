# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    side_grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Establish each palm contact while the floor still carries the box.
    walk(plan, 2)
    append_mode(plan, left_ee=side_grasp["left_ee"])
    append_mode(plan, right_ee=side_grasp["right_ee"])
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the positive-Y edge and bring the left palm onto the box lid.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 2)
    append_mode(plan, left_ee=(14, 1))

    # The palm moves with the box while its bottom slides on the tabletop.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1), right_ee=())

    # Use the +X end face to guide the turn while the box rests at the corner.
    append_mode(plan, left_ee=(), right_ee=(4, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())
    append_mode(plan, **side_grasp)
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