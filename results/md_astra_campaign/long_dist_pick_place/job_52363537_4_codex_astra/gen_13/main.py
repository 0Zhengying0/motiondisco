# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    walk(plan, 2)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, yellow_box=())

    feet = ("right_sole", "left_sole")
    planted = {foot: plan[foot][-1] for foot in feet}

    for step in range(1, 8):
        swing = feet[(step - 1) % 2]
        stance = feet[step % 2]
        append_mode(plan, **{swing: (), stance: planted[stance]})

        if step in (3, 5, 7):
            append_mode(plan, **{swing: planted[swing]})

    append_mode(plan, yellow_box=(6, 2, 1))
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
