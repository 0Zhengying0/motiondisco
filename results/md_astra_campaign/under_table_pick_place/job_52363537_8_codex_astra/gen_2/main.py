# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the opening and grasp while the box is stationary.
    walk(plan, 3)
    append_mode(plan, left_ee=(27, 1), right_ee=(29, 1))

    # Allow a floor-supported pull through the opening. The solver
    # chooses the foot placements and the distance the box slides.
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 2)
    append_mode(plan, white_box=(6, 1, 1))

    # Lift from double support and keep both hands on the box while
    # repositioning for the placement.
    append_mode(plan, white_box=())
    walk(plan, 2)

    # Transfer the load to the tabletop before releasing the grasp.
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
