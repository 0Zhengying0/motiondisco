# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)
    short_table_left = (3, 2)
    on_short_table = (6, 2, 1)
    on_tall_table = (6, 8, 1)
    sliding_on_tall_table = (6, 8, 2)

    def stage_box():
        append_mode(plan, left_ee=box_left, right_ee=box_right)
        append_mode(plan, white_box=())
        walk(plan, 10)
        append_mode(plan, white_box=on_short_table)
        append_mode(plan, left_ee=(), right_ee=())

    def regrip_from_side():
        walk(plan, 4)
        append_mode(plan, right_ee=short_table_left)
        walk(plan, 3)
        append_mode(plan, right_ee=())
        append_mode(plan, left_ee=box_left, right_ee=box_right)

    def carry_and_place():
        append_mode(plan, white_box=())
        walk(plan, 5)
        append_mode(plan, white_box=sliding_on_tall_table, right_ee=())
        walk(plan, 2)
        append_mode(plan, white_box=on_tall_table)
        append_mode(plan, left_ee=())

    stage_box()
    regrip_from_side()
    carry_and_place()
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene