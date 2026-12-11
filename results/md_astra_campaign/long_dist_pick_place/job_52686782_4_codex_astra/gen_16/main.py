# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, yellow_box=())

    # Cover the roughly 2 m approach in six swings. Each touchdown
    # restores double support before the opposite foot lifts.
    swing_order = ("right_sole", "left_sole") * 3
    for index, sole in enumerate(swing_order):
        if index == len(swing_order) - 1:
            # Transfer the load while both feet are planted. Sliding
            # contact lets the hands finish positioning the box.
            append_mode(plan, yellow_box=(6, 2, 2))

        floor_contact = plan[sole][-1]
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: floor_contact})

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
