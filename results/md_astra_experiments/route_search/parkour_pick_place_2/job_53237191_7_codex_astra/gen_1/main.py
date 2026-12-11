# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    tabletop = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # Lift from the floor and approach the near edge of the low table.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))

    # Establish the first brace while the other hand steadies the box.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=tabletop, left_ee=())
    append_mode(plan, left_ee=tabletop)

    # Keep both hands planted until both feet have completed the climb.
    for sole in ("right_sole", "left_sole"):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: tabletop})

    # Adjust the stance while the box still rests on the low table.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())

    # Carry toward the shared edge and unload in double support.
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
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
