# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Carry the box around the short table using a supported floor waypoint."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Adjust the stance for the low pickup. Lift only after both hands engage.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Carry around the near corner and park the box on the floor. The next
    # hand contact locates this set-down beside the short table's -Y face.
    walk(plan, 6)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(15, 1))

    # Leave the floor waypoint with both hands engaged and approach the
    # low-X edge of the tall table. Both soles use the floor throughout.
    append_mode(plan, white_box=())
    walk(plan, 8)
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