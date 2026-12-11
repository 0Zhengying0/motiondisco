# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Each walking leg ends in double support for a stationary reach.
    # Face 11 points toward -y. Face 10 points toward the far side (+x).
    for steps, face_id in ((7, 11), (4, 10)):
        walk(plan, steps)
        append_mode(plan, left_ee=(face_id, 1))
        append_mode(plan, left_ee=())

    walk(plan, 5)

    assert plan["left_sole"][-1] == plan["right_sole"][-1] == (1, 1)
    assert all(
        contact == () or contact[-1] == 1
        for seq in plan.values()
        for contact in seq
    )
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
