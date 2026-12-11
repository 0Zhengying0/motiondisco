# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    floor = (1, 1)
    short_top = (2, 1)
    walk(plan, 2)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top)

    # Move both feet on top before staging the box within reach of the far floor.
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=short_top)

    # The table supports the box while the lead foot finds the far floor.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor)

    # Restore the forward grasp while the trailing foot is still on top.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=grasp["left_ee"])
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=floor)

    # Position both feet on the far floor before fixing the box in place.
    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
    assert all(not c or c[-1] == 1 for seq in plan.values() for c in seq)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene