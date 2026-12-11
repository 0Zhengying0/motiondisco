# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the outside edge at y = 1.50 with both hands free.
    walk(plan, 7)

    # Keep the table on the robot's right while rounding its end.
    append_mode(plan, right_ee=(3, 1))
    walk(plan, 4)
    append_mode(plan, right_ee=())

    # Walk back toward the centerline and finish in double support.
    walk(plan, 7)

    for contacts in plan.values():
        for contact in contacts:
            if contact and contact[-1] != 1:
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
