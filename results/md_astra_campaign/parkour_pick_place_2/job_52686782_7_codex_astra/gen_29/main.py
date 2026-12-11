# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    short_top = (6, 2, 1)
    tall_top = (6, 8, 1)

    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=short_top)

    # Move alongside the short table while it supports the box.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)
    append_mode(plan, left_ee=(18, 1), right_ee=(3, 1))
    append_mode(plan, white_box=(6, 2, 2), right_ee=(3, 2))
    walk(plan, 4)

    # Stop the box before switching from the rear push to a two-hand lift.
    append_mode(plan, white_box=short_top, left_ee=(), right_ee=())
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 4)

    # Keep the solved double-support mode 29, then extend the loaded approach.
    walk(plan, 4)
    append_mode(plan, white_box=tall_top)

    # Unload the far hand before pushing inward with the near hand.
    append_mode(plan, right_ee=())
    append_mode(plan, white_box=(6, 8, 2))
    walk(plan, 2)
    append_mode(plan, white_box=tall_top, left_ee=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene