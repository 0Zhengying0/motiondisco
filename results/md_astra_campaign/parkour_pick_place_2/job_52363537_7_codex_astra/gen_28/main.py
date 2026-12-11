# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)
    short_table_right = (5, 1)
    on_short_table = (6, 2, 1)
    on_tall_table = (6, 8, 1)
    sliding_on_tall_table = (6, 8, 2)

    def stage_box():
        append_mode(plan, left_ee=box_left, right_ee=box_right)
        append_mode(plan, white_box=())
        walk(plan, 2)
        append_mode(plan, white_box=on_short_table)
        append_mode(plan, left_ee=(), right_ee=())

    def regrip_from_side():
        walk(plan, 4)
        append_mode(plan, left_ee=short_table_right)
        append_mode(plan, left_ee=(), right_ee=box_right)
        append_mode(plan, left_ee=box_left)

    def carry_and_place():
        # Move the box toward the corner while the short table carries its weight.
        append_mode(plan, white_box=(6, 2, 2))
        walk(plan, 4)
        append_mode(plan, white_box=on_short_table, left_ee=())

        # Keep the staged box within reach while locating the tall table's near side.
        append_mode(plan, left_ee=(11, 1))
        append_mode(plan, left_ee=())
        append_mode(plan, left_ee=box_left)
        append_mode(plan, white_box=())
        walk(plan, 4)

        # Release the far hand at touchdown and push inward with the right hand.
        append_mode(plan, left_ee=(), white_box=sliding_on_tall_table)
        walk(plan, 2)
        append_mode(plan, white_box=on_tall_table)
        append_mode(plan, right_ee=())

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