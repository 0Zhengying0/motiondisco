# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    from math import ceil

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = plan["left_sole"][0]

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, yellow_box=())

    carry_distance = 2.50 - 0.50
    steps = ceil(carry_distance / 0.30) + 1
    for step in range(1, steps + 1):
        right_swings = step % 2 == 1
        append_mode(
            plan,
            left_sole=floor if right_swings else (),
            right_sole=() if right_swings else floor,
        )
        if step in (1, steps - 1):
            append_mode(plan, left_sole=floor, right_sole=floor)

    append_mode(plan, left_sole=floor, right_sole=floor, yellow_box=(6, 2, 1))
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