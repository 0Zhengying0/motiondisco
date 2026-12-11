# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    left_grip = (15, 1)
    right_grip = (17, 1)

    append_mode(plan, left_ee=left_grip, right_ee=right_grip)
    append_mode(plan, white_box=())
    walk(plan, 12)

    # Park the box and establish the right palm on the +Y side.
    append_mode(plan, white_box=(6, 2, 1), right_ee=())
    append_mode(plan, right_ee=(3, 1))

    # Walk alongside the parked box with the palm free to slide along +Y's face.
    append_mode(plan, left_ee=(), right_ee=(3, 2))
    walk(plan, 4)

    # Round the corner and settle both feet within reach of the +X face.
    append_mode(plan, right_ee=(), right_sole=())
    append_mode(plan, right_sole=(1, 1), left_sole=())
    append_mode(plan, left_sole=(1, 1), right_ee=(4, 1))

    # Recover the box from this stance before releasing its support.
    append_mode(plan, left_ee=left_grip, right_ee=())
    append_mode(plan, right_ee=right_grip)
    append_mode(plan, white_box=())

    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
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