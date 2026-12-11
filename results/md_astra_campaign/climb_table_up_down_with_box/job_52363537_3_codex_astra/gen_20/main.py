# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}
    release = {"left_ee": (), "right_ee": ()}

    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **release)

    # Four approach swings, one braced swing, then six swings to retrieval.
    swing_order = ("right_sole", "left_sole")
    for step in range(11):
        swing = swing_order[step % 2]
        stance = swing_order[(step + 1) % 2]
        updates = {swing: (), stance: floor}

        if step == 4:
            # Land the left foot and establish the handhold in double support.
            append_mode(plan, left_sole=floor, left_ee=(5, 1))
        elif step == 5:
            # The right foot takes the load as the left hand and foot release.
            updates["left_ee"] = ()

        append_mode(plan, **updates)

    append_mode(plan, right_sole=floor)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, **release)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene