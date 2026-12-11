# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Cross the short table with the box supported during ascent and descent."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Adjust the stance for the low pickup. Lift only after both hands engage.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Park the box at the near edge and brace both palms for the climb.
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(2, 1))

    # Guide the box across the top toward the +X edge facing the tall table.
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))

    # The table carries the parked box. Brace the left palm for the descent.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(1, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(1, 1))

    # Recover the two-sided grasp from the floor for the final carry.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=())
    walk(plan, 6)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene