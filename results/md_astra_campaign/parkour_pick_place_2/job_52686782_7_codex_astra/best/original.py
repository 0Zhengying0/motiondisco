# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Stage the box on the short table, push it along the top, then lift it."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Pick up the box by its opposing Y faces and set it on the short table.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach from +Y. The right hand can push toward +X from the back face.
    walk(plan, 4)
    append_mode(plan, left_ee=(3, 2))
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1), left_ee=())

    # Reach the tall table's near side before taking the opposing +X grasp.
    append_mode(plan, left_ee=(9, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(16, 1))

    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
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
