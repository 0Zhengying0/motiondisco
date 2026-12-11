# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Stage the box and locate the negative-y aisle, preserving modes 0–12.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 5)
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, left_ee=())

    # The palm sticks to the lid while the box bottom slides on the table.
    append_mode(plan, left_ee=(14, 1))
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1))

    # Keep one hand on the supported box while rounding the downstream corner.
    append_mode(plan, right_ee=(17, 1), left_ee=())
    walk(plan, 2)
    append_mode(plan, left_ee=(4, 1))
    append_mode(plan, left_ee=())

    # Complete the opposing grasp before lifting for the final carry.
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene