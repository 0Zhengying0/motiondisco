# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)

    # Close the side grasp as the second approach step lands.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor, left_sole=())
    append_mode(plan, left_sole=floor, left_ee=(27, 1), right_ee=(29, 1))

    # Step back left foot first so the right foot can support the initial pull.
    append_mode(plan, white_box=(6, 1, 2))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=floor, right_sole=())
    append_mode(plan, right_sole=floor, white_box=(6, 1, 1))

    # Lift with both feet planted. Keep the grasp through the return steps.
    append_mode(plan, white_box=())
    walk(plan, 3)

    # Transfer the load to the tabletop before opening the grasp.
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