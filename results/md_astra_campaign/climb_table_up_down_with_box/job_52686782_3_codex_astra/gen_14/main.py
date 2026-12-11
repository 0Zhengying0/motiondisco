# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Pick up the box and park it on the tabletop.
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Use the negative-y table face as a waypoint around the near corner.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, left_ee=())
    walk(plan, 5)

    # Keep the box supported while transferring the left palm to its side.
    append_mode(plan, left_ee=(8, 1))
    append_mode(plan, right_ee=(11, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(9, 1))

    # Carry the box clear of the far edge and set it down in double support.
    append_mode(plan, white_box=())
    walk(plan, 6)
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
