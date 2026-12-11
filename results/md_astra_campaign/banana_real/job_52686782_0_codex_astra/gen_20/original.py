# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table_top = (2, 1)
    crate_top = (14, 1)

    # Brace on the table and climb onto the floor-supported crate.
    walk(plan, 2)
    append_mode(plan, right_ee=table_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)

    # Plant the right foot on the table and grasp both sides of the crate.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))

    # Lift the crate, bring the left foot up, and set the crate on the table.
    append_mode(plan, left_sole=(), crate=())
    append_mode(plan, left_sole=table_top)
    append_mode(plan, crate=(6, 2, 2))

    # Guide the supported crate during the steps, then leave it stationary.
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1), left_ee=(), right_ee=())

    # Climb onto the crate and grasp opposite faces of the banana.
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