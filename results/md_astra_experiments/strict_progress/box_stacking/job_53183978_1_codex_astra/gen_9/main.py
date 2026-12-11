# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Stack green on white, then place the pair on yellow."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Take two approach steps before establishing the staged grasp.
    walk(plan, 2)
    append_mode(plan, left_ee=(9, 1))
    append_mode(plan, right_ee=(11, 1))
    append_mode(plan, green_box=())
    append_mode(plan, green_box=(6, 14, 1))

    # Release the supported box on the first step and grasp white on landing.
    append_mode(plan, left_ee=(), right_ee=(), right_sole=())
    append_mode(plan, right_sole=(1, 1), left_sole=())
    append_mode(plan, left_sole=(1, 1), left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 20, 1))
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