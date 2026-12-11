# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Box, left grasp face, right grasp face, destination top,
    # steps to approach the box, steps while carrying it.
    transfers = (
        ("white_box", 15, 17, 20, 2, 2),
        ("green_box", 9, 11, 14, 3, 3),
    )

    for box, left_face, right_face, support_top, approach_steps, carry_steps in transfers:
        walk(plan, approach_steps)
        append_mode(plan, left_ee=(left_face, 1), right_ee=(right_face, 1))
        append_mode(plan, **{box: ()})

        walk(plan, carry_steps)
        append_mode(plan, **{box: (6, support_top, 1)})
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
