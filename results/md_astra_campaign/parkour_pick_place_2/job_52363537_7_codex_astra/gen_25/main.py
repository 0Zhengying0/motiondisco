# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)
    box_top = (14, 1)
    tall_table_far_end = (10, 1)

    # Reproduce modes 0–34 of the longest IK-feasible prefix.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 10)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 5)

    # The left palm stays on the parked box. With both feet planted, the
    # right palm must reach the +X face at the far end of the tall table.
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=tall_table_far_end)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)

    # Lift from the constrained stance and allow three steps to place.
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))

    # Transfer to a top palm for the supported slide, then park and release.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_top, left_ee=(), white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
