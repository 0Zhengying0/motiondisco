# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)
    short_table_side = (3, 1)
    on_short_table = (6, 2, 1)
    on_tall_table = (6, 8, 1)

    # Lift from the floor and stage the box on the near part of the short table.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=on_short_table)
    append_mode(plan, left_ee=(), right_ee=())

    # Walk around the short table. Touching its side selects the positive-y route.
    walk(plan, 6)
    append_mode(plan, right_ee=short_table_side)
    append_mode(plan, right_ee=())
    walk(plan, 2)

    # Regrip before lifting, then keep both hands on the box through touchdown.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=on_tall_table)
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
