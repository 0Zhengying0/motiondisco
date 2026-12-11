# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    short_top = (2, 1)
    tall_top = (8, 1)
    box_left = (15, 1)
    box_right = (17, 1)
    box_back = (18, 1)

    # Carry the box to the short table and let the table take its weight.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Climb with both palms braced and one foot planted throughout.
    walk(plan, 2)
    append_mode(plan, left_ee=short_top, right_ee=short_top)
    for sole in ("right_sole", "left_sole"):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: short_top})
    append_mode(plan, left_ee=(), right_ee=())

    # Push from the -X face. The short table supports the box while
    # the feet reposition and the free hand reaches the destination.
    walk(plan, 2)
    append_mode(plan, right_ee=box_back)
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 3)
    append_mode(plan, left_ee=tall_top)
    append_mode(plan, white_box=(6, 2, 1))

    # Change to an opposing grasp while the box is still supported.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)

    # Transfer across the gap from double support on the short table.
    append_mode(plan, white_box=())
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