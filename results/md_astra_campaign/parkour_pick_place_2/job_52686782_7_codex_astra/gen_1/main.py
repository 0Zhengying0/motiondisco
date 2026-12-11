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
    walk(plan, 3)
    append_mode(plan, white_box=short_table)
    append_mode(plan, left_ee=(), right_ee=())

    # Leave the box supported while rounding the near corner. The +Y side
    # contact gives the solver a waypoint outside the short table's footprint.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 2)
    append_mode(plan, right_ee=())

    # Move the box along the tabletop under a two-handed grasp. Stop the
    # slide in double support before lifting across the 0.40 m height change.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 3)
    append_mode(plan, white_box=short_table)
    append_mode(plan, white_box=())
    walk(plan, 2)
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
