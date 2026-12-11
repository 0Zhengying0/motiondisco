# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    soles = ("right_sole", "left_sole")
    steps_per_leg = 7

    for step in range(2 * steps_per_leg + 1):
        swing = soles[step % 2]
        stance = soles[(step + 1) % 2]
        updates = {swing: (), stance: floor}

        append_mode(plan, **updates)

        if step + 1 == steps_per_leg:
            # Land in double support and touch the table's outer (+y) face.
            append_mode(plan, **{swing: floor}, right_ee=(3, 1))
        elif step == steps_per_leg:
            # Release the hand as the crossing step lands.
            append_mode(plan, **{swing: floor}, right_ee=())

    append_mode(plan, **{swing: floor})
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene