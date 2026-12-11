# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    # Carry over the short table before approaching the high table.
    for step in range(12):
        surface = (1, 1) if step < 5 else (2, 1)
        if step % 2:
            append_mode(plan, left_sole=(), right_sole=surface)
        else:
            append_mode(plan, left_sole=surface, right_sole=())
    append_mode(plan, left_sole=(2, 1), right_sole=(2, 1))
    # Stage within reach of both the tabletop stance and the far-floor stance.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)

    # Keep a palm on the short table until both feet have landed.
    append_mode(plan, left_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(1, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(1, 1))
    append_mode(plan, left_ee=())

    # Establish a fresh grasp from the floor and carry to the placement pose.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(contact[-1] == 1 for seq in plan.values() for contact in seq if contact)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene