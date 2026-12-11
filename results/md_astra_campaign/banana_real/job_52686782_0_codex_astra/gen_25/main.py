# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    table_top = (2, 1)
    crate_top = (14, 1)
    hands_free = {"left_ee": (), "right_ee": ()}

    def climb(destination):
        """Transfer each sole in turn, keeping the other planted."""
        for sole in ("right_sole", "left_sole"):
            append_mode(plan, **{sole: ()})
            append_mode(plan, **{sole: destination})

    # Approach, grasp, and finish the carry with both feet on the floor.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 3)
    append_mode(plan, crate=(6, 2, 1))

    # Adjust the floor stance and brace both hands for the higher climb.
    append_mode(plan, left_sole=(), **hands_free)
    append_mode(plan, left_sole=floor, left_ee=table_top, right_ee=table_top)
    climb(table_top)

    # Reposition on the table, landing both feet before the crate ascent.
    append_mode(plan, right_sole=(), **hands_free)
    append_mode(plan, right_sole=table_top, left_sole=())
    append_mode(plan, left_sole=table_top)
    climb(crate_top)

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
