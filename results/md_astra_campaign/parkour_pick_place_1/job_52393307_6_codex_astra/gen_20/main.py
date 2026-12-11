# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def transfer_box(left_face, right_face, carry_steps, support_face):
        append_mode(plan, left_ee=(left_face, 1), right_ee=(right_face, 1))
        append_mode(plan, white_box=())
        if carry_steps:
            walk(plan, carry_steps)
        append_mode(plan, white_box=(6, support_face, 1))
        append_mode(plan, left_ee=(), right_ee=())

    # Stage the box on the short table from the initial approach stance.
    walk(plan, 2)
    transfer_box(left_face=15, right_face=17, carry_steps=0, support_face=2)

    # Reach the negative-y edge and start the guided step from the solved prefix.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 2))
    append_mode(plan, right_sole=())

    # Finish that step in double support and free the hand for the side pickup.
    append_mode(plan, right_sole=(1, 1), left_ee=())
    walk(plan, 3)

    # Facing +Y puts the -X box face on the robot's left and +X on its right.
    transfer_box(left_face=18, right_face=16, carry_steps=8, support_face=8)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene