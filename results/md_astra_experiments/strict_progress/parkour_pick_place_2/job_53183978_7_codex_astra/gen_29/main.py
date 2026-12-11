# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Stage the box, climb the short table, and carry the box to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    short_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # Keep both hands on the box until its bottom rests on the short table.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Adjust the floor stance, then brace both palms for the high first step.
    walk(plan, 2)
    append_mode(plan, left_ee=short_top, right_ee=short_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top)
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition on the tabletop before taking the load again.
    walk(plan, 3)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())

    # Land within two-hand reach of the short table's positive-X edge.
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))

    # Change to a rear push while the tall table supports the box.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, left_ee=(), white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene