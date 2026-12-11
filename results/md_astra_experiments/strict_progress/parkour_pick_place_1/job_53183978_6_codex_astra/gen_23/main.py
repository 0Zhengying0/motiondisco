# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    hands_free = {"left_ee": (), "right_ee": ()}

    # Push from above so the floor supports the box during the detour.
    append_mode(plan, left_ee=(14, 1))
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 4)

    # Follow the +Y face, then round the corner to the +X face.
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())
    walk(plan, 3)
    append_mode(plan, right_ee=(4, 2))

    # Stop the box on the floor before moving either hand to a side grip.
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, **hands_free)
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())

    # Carry through the gap to the tall table.
    walk(plan, 4)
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