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

    # Choose a floor stance within reach of both the box and the low table.
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 2, 1))

    # Establish the first brace while the other hand steadies the box.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=tabletop, left_ee=())
    append_mode(plan, left_ee=tabletop)

    # Keep the left brace through the trailing foot's landing.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tabletop)
    append_mode(plan, right_ee=(), left_sole=())
    append_mode(plan, left_sole=tabletop)
    append_mode(plan, left_ee=())

    # Allow a turn toward +Y before grasping the opposing X faces.
    walk(plan, 3)
    box_back = (18, 1)
    box_front = (16, 1)
    append_mode(plan, left_ee=box_back, right_ee=box_front)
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