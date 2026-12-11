# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    short_table = (6, 2, 1)
    tall_table = (6, 8, 1)

    # The box starts within reach. Secure it before lifting it off the floor.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=short_table)
    append_mode(plan, left_ee=(), right_ee=())

    # Brace at the edge while the tabletop supports the box.
    walk(plan, 2)
    tabletop_contact = (2, 1)
    append_mode(plan, left_ee=tabletop_contact, right_ee=tabletop_contact)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tabletop_contact, left_sole=())
    append_mode(plan, left_sole=tabletop_contact)
    append_mode(plan, left_ee=(), right_ee=())

    # Establish a stance beside the box, then carry it toward the tall table.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=tall_table)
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