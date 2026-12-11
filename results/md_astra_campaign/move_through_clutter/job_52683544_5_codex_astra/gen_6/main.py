# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)

    walk(plan, 7)
    append_mode(plan, left_ee=(11, 1))

    # Release the waypoint as the right foot starts the departure.
    for step in range(7):
        if step % 2 == 0:
            append_mode(plan, left_ee=(), left_sole=floor, right_sole=())
        else:
            append_mode(plan, left_sole=(), right_sole=floor)

    append_mode(plan, right_sole=floor)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene