# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Use the crate as a step, then position it on the table for the grasp."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    crate_top = (14, 1)
    table_top = (2, 1)

    walk(plan, 2)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)

    # Plant the right foot on the table before unloading the crate.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, crate=())
    append_mode(plan, left_sole=table_top)

    # Carry the crate over the edge, then adjust it with its weight supported.
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 2))
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene