# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the opening and establish palm contact before applying traction.
    walk(plan, 3)
    append_mode(plan, right_ee=(26, 1))
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 2)

    # Park the box on the floor so it stays put throughout the grasp change.
    append_mode(plan, white_box=(6, 1, 1), left_ee=(27, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(29, 1))

    # Lift in double support, then reposition with the side grasp maintained.
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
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
