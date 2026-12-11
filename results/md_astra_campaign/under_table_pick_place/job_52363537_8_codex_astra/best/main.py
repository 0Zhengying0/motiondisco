# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the opening and establish the grasp while the box is at rest.
    walk(plan, 3)
    append_mode(plan, left_ee=(27, 1), right_ee=(29, 1))

    # Allow the box to slide out on its bottom face as the robot steps back.
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 2)

    # Lift from double support, then reposition while carrying the box.
    append_mode(plan, white_box=())
    walk(plan, 3)

    # Set the box down, guide it across the top, and release once it sticks.
    placement = (
        {"white_box": (6, 2, 2)},
        {"white_box": (6, 2, 1)},
        {"left_ee": (), "right_ee": ()},
    )
    for updates in placement:
        append_mode(plan, **updates)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
