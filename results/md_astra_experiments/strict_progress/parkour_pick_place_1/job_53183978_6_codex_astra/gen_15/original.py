# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the box from -X and grasp its opposing Y faces.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Stage the box on the short table so the robot can move independently.
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the -Y edge. The table supports the box during the regrasp.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, right_ee=(16, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(18, 1))

    # From -Y, the left hand is on -X and the right hand is on +X.
    # Keep both palms fixed on the box while its bottom slides on the table.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 3)

    # Lift from the short table and carry around its far corner.
    append_mode(plan, white_box=())
    walk(plan, 8)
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
