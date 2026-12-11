# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    hands_free = {"left_ee": (), "right_ee": ()}

    # Lift before advancing toward the near edge of the short table.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **hands_free)

    # Reach the +Y side while the box rests on the short table.
    walk(plan, 5)
    append_mode(plan, right_ee=(3, 2))
    append_mode(plan, left_ee=(14, 1))

    # Guide the box with the left palm as its bottom slides on the top.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())
    walk(plan, 2)
    append_mode(plan, right_ee=(4, 1))

    # Park the box within reach of the +X face before changing grips.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **hands_free)
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())

    # Carry to the tall table and establish support before letting go.
    walk(plan, 6)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, **hands_free)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene