# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table = (2, 1)
    box_top = (8, 1)

    # Approach the near edge and brace before stepping onto the box.
    walk(plan, 2)
    append_mode(plan, right_ee=table)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)

    # Establish the low grasp while the right foot is still on the floor.
    append_mode(plan, left_ee=(9, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table)

    # Complete the grasp with both feet supported.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(11, 1))

    # Unload the box before lifting it as the left foot joins the right.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=table, white_box=())

    walk(plan, 2)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
