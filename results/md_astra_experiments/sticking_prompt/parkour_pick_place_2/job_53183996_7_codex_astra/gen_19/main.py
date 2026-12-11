# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    short_top = (6, 2, 1)
    tall_top = (6, 8, 1)

    # Pick up the box before advancing into its original footprint.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=short_top)
    append_mode(plan, left_ee=(), right_ee=())

    # Walk around the near corner while the short table carries the load.
    walk(plan, 6)
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    walk(plan, 2)

    # Face inward from +y and grip the box across its x axis.
    append_mode(plan, left_ee=(16, 1), right_ee=(18, 1))

    # Carry from the side of the short table to the tall tabletop.
    append_mode(plan, white_box=())
    walk(plan, 6)
    append_mode(plan, white_box=tall_top)
    append_mode(plan, left_ee=(), right_ee=())

    assert all(
        contact[-1] == 1
        for seq in plan.values()
        for contact in seq
        if contact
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