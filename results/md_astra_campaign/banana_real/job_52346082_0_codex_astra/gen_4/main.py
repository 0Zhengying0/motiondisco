# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    crate_top = (14, 1)

    def step(sole, destination):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: destination})

    # Use the table for hand support while climbing the floor-level crate.
    walk(plan, 2)
    append_mode(plan, left_ee=table_top)
    step("right_sole", crate_top)
    step("left_sole", crate_top)
    step("right_sole", table_top)

    # Secure the crate while it still rests on the floor.
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, crate=())
    append_mode(plan, left_sole=table_top)

    # Make room for the crate and set its bottom face on the tabletop.
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the raised crate and establish double support before grasping.
    walk(plan, 2)
    step("right_sole", crate_top)
    step("left_sole", crate_top)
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
