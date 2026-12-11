# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    side_grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Lift with both hands and carry the box toward the +Y flank.
    append_mode(plan, **side_grasp)
    append_mode(plan, white_box=())
    walk(plan, 6)
    append_mode(plan, white_box=(6, 1, 1))

    # Keep the box within reach while adjusting stance beside the table.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 2)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))

    # Carry from the flank to the tall table with both hands.
    append_mode(plan, white_box=())
    walk(plan, 8)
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