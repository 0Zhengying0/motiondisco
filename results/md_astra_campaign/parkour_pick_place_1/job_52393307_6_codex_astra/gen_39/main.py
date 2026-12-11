# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    floor = (1, 1)
    short_table_rest = (6, 2, 1)

    # Stage the box on the short table and approach its negative-y edge.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=short_table_rest)
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor)
    walk(plan, 3)

    # Brace against the table while pushing the back face of the box.
    append_mode(plan, right_ee=(5, 2))
    append_mode(plan, left_ee=(18, 1))
    append_mode(plan, white_box=(6, 2, 2))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor, left_sole=())

    # Release the brace on the third step and park the box in double support.
    append_mode(plan, left_sole=floor, right_sole=(), right_ee=())
    append_mode(plan, right_sole=floor, white_box=short_table_rest)
    append_mode(plan, left_ee=())

    # Reposition with empty hands, then carry with the original side grasp.
    walk(plan, 4)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 6)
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