# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Keep the pickup and carry prefix that solved through mode 15.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 12)

    # Park the box while changing from a side grasp to a rear push.
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=(18, 1), right_ee=(3, 2))

    # The floor bears the load while the right hand follows the north side.
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())
    walk(plan, 5)

    # Stop within arm's reach of the tall table's near (-X) face.
    append_mode(plan, white_box=(6, 1, 1), right_ee=(13, 1))
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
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