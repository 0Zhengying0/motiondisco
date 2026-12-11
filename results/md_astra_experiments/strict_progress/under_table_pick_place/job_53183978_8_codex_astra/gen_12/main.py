# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Extract the box with a top contact, regrasp it on the floor, and lift."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the open end with the box resting on the floor.
    walk(plan, 3)
    append_mode(plan, left_ee=(26, 1))

    # Keep the palm fixed on the box while its bottom slides on the floor.
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 2)

    # Park the box and secure its right side before moving the left hand.
    append_mode(plan, white_box=(6, 1, 1), right_ee=(29, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(27, 1))

    # Lift in double support. Both side contacts persist during the carry.
    append_mode(plan, white_box=())
    walk(plan, 3)

    # Slide the supported box to its target, settle it, then release.
    append_mode(plan, white_box=(6, 2, 2))
    append_mode(plan, white_box=(6, 2, 1))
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