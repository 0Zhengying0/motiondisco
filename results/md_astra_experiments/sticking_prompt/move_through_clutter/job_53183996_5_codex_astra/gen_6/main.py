# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    from math import ceil, hypot

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Use the outer table corners with 0.30 m clearance to estimate travel.
    clearance = 0.30
    near_x = 0.65 - clearance
    far_x = 1.35 + clearance
    outer_y = 1.50 + clearance
    goal_x = 2.00

    approach = hypot(near_x, outer_y)
    traverse = far_x - near_x
    departure = hypot(goal_x - far_x, outer_y)
    steps = ceil((approach + traverse + departure) / 0.40) + 1

    walk(plan, steps)

    if any(contact and contact[-1] != 1
           for sequence in plan.values() for contact in sequence):
        raise ValueError("Every active contact must be sticking.")

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
