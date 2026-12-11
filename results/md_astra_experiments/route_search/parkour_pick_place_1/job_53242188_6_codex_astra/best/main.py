# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    short_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # The box starts within reach. Secure both sides before lifting it.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)

    # Carry the box up, keeping one sole planted throughout each step.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top)

    # The later floor-level regrasp constrains this placement to be
    # reachable from the far edge. Leave the box here during the descent.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Give each foot a fresh tabletop foothold before committing the palms.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top)
    append_mode(plan, left_ee=short_top)
    append_mode(plan, right_ee=short_top)

    # Keep both palms planted through the first floor landing, then
    # free the right arm as weight transfers onto the right foot.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor)
    append_mode(plan, right_ee=())
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=floor)
    append_mode(plan, left_ee=())

    # Lift from the far floor and reposition both soles before touchdown.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(not contact or contact[-1] == 1
               for seq in plan.values() for contact in seq)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
