# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table = (2, 1)
    crate_top = (14, 1)
    free = ()

    walk(plan, 2)

    # Establish the table brace as the first foot lands on the crate.
    append_mode(plan, right_sole=free)
    append_mode(plan, right_sole=crate_top, left_ee=table)
    append_mode(plan, left_sole=free)
    append_mode(plan, left_sole=crate_top)

    # Keep the brace until the left foot reaches the tabletop.
    append_mode(plan, left_sole=free)
    append_mode(plan, left_sole=table)
    append_mode(plan, left_ee=free, right_ee=(17, 1))
    append_mode(plan, left_ee=(15, 1), right_sole=free)

    # Lift with both hands, then establish double support before placement.
    append_mode(plan, crate=free)
    append_mode(plan, right_sole=table)
    append_mode(plan, crate=(6, 2, 1))

    # Mount the resting crate and complete the grasp one hand at a time.
    append_mode(plan, left_ee=free, right_ee=free, right_sole=free)
    append_mode(plan, right_sole=crate_top, left_sole=free)
    append_mode(plan, left_sole=crate_top, left_ee=(9, 1))
    append_mode(plan, right_ee=(11, 1))
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene