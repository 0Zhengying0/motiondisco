# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Retain the previously solved prefix through mode 15.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 12)

    # Keep both hands on the box for the approach to the tall table.
    walk(plan, 4)

    # Ground the box while the right hand locates the short table's +Y side.
    append_mode(plan, white_box=(6, 1, 1), right_ee=())
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=grasp["right_ee"])
    append_mode(plan, white_box=())
    walk(plan, 8)

    # Establish a floor stance within reach of the tall table's -X face.
    append_mode(plan, white_box=(6, 1, 1), right_ee=())
    append_mode(plan, right_ee=(12, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=grasp["right_ee"])

    # Lift from that stance and adjust both feet before setting the box down.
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