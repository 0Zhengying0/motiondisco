# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Adjust the stance before taking the low, two-handed grasp.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Carry toward the outside of the short table and park on the floor.
    walk(plan, 7)
    append_mode(plan, white_box=(6, 1, 1))

    # Keep the parked box within reach while locating the table's -Y side.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, right_ee=())

    # Leave the left palm planted while stepping into reach of the +X end.
    walk(plan, 2)
    append_mode(plan, right_ee=(4, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition both feet for the pickup and the turn toward the tall table.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    walk(plan, 7)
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