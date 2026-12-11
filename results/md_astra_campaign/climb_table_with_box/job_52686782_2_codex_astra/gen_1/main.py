# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}

    # Establish the grasp before lifting. Keep both hands on the box
    # until its bottom face has settled on the tabletop.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Shuffle up to the edge, then establish both palm contacts
    # before taking weight off either foot.
    walk(plan, 2)
    append_mode(plan, left_ee=table_top, right_ee=table_top)

    # Keep both hands planted through the split-level stance.
    for sole in ("right_sole", "left_sole"):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: table_top})

    # Set the final stance while the table still carries the box.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
