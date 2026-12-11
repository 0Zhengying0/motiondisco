# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Keep the verified initial grasp. Lift before walking toward the
    # near corner of the short table, where the box can be staged.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Walk empty-handed to the +Y side. A sliding palm contact lets the
    # solver move the robot along this specific side of the table.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 2)

    # Facing the box from +Y, the robot's left is toward +X. Acquire
    # that face while releasing the guide hand, then close the grasp.
    append_mode(plan, left_ee=(16, 1), right_ee=())
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, white_box=())

    # Allow room to clear the corner and turn toward the tall table.
    walk(plan, 7)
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
