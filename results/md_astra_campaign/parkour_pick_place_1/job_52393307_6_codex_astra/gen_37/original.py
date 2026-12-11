# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    short_table_rest = (6, 2, 1)

    # Keep the side grasp as the short table takes the box's weight.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=short_table_rest)

    # Guide the supported box with both hands, then park it before letting go.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 5)
    append_mode(plan, white_box=short_table_rest)
    append_mode(plan, left_ee=(), right_ee=())

    # Allow an independent floor approach to the staged box before lifting.
    walk(plan, 6)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 5)
    walk(plan, 4)

    # Guide the box into position while the tall table supports its weight.
    append_mode(plan, white_box=(6, 8, 2))
    walk(plan, 2)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene