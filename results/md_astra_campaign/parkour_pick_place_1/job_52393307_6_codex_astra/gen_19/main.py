# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    short_table_rest = (6, 2, 1)

    # Preserve the solved pickup, set-down, and four unloaded approach steps.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=short_table_rest)
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)

    # Keep the palm fixed to the lid while the box can slide on the tabletop.
    append_mode(plan, left_ee=(14, 1))
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 4)
    append_mode(plan, white_box=short_table_rest, left_ee=())

    # Allow an independent floor approach to the staged box before lifting.
    walk(plan, 6)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 5)

    # Transfer the load in double support, then settle into the goal stance.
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
