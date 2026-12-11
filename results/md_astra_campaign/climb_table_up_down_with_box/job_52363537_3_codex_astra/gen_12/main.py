# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Lift before advancing so the box can clear the near table edge.
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Round the negative-y edge with the table on the robot's left.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 2))
    walk(plan, 3)
    # Release the table on the first swing and round the corner hands-free.
    append_mode(plan, left_ee=(), right_sole=())
    append_mode(plan, right_sole=(1, 1), left_sole=())
    append_mode(plan, left_sole=(1, 1), right_sole=())
    append_mode(plan, right_sole=(1, 1), left_sole=())
    append_mode(plan, left_sole=(1, 1))

    # Grasp both sides of the supported box before lifting.
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, white_box=())

    # Give both feet room to back away before lowering the box to the floor.
    walk(plan, 4)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, left_ee=(), right_ee=())
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene