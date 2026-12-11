# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    from math import ceil

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def walk_distance(distance: float) -> None:
        walk(plan, ceil(distance / 0.4) + 1)

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Lift before stepping so the box clears the near edge of the short table.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk_distance(0.35)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Round the near corner, then follow the negative-y side toward pickup.
    walk_distance(1.05)
    append_mode(plan, left_ee=(5, 2))
    walk_distance(0.65)
    append_mode(plan, left_ee=())

    # Lift from the short table and finish the carry in double support.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk_distance(1.6)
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
