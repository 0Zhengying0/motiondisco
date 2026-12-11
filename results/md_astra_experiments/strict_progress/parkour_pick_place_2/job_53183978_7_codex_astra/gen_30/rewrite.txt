# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    side_grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    hands_free = {"left_ee": (), "right_ee": ()}
    short_top = (2, 1)

    # Stage the box and free both hands before repositioning on the floor.
    append_mode(plan, **side_grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **hands_free)
    walk(plan, 3)

    # Brace with both palms and transfer sole support from floor to tabletop.
    append_mode(plan, left_ee=short_top, right_ee=short_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top, left_sole=())
    append_mode(plan, left_sole=short_top)
    append_mode(plan, **hands_free)

    # Recover the box and approach the edge facing the tall table.
    walk(plan, 2)
    append_mode(plan, **side_grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)

    # Keep both hands on the box through touchdown and final adjustment.
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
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