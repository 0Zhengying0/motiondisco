# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Lift from the floor and stage the box within reach of the side aisle.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # The short table supports the box while the robot rounds its corner.
    walk(plan, 5)
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1), left_ee=())

    # The right hand keeps the box within reach during the +X face touch.
    append_mode(plan, left_ee=(4, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(15, 1))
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