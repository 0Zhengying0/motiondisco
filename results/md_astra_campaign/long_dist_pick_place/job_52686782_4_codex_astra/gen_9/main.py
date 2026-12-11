# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))

    # Keep the box supported as the robot takes its first two steps.
    append_mode(plan, right_sole=(), yellow_box=(6, 1, 2))
    append_mode(plan, right_sole=floor, left_sole=())
    append_mode(plan, left_sole=floor)

    # Lift in double support, with four steps left to approach the table.
    append_mode(plan, yellow_box=())
    walk(plan, 4)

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