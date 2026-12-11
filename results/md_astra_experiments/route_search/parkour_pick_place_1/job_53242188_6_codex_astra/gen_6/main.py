# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    floor = (1, 1)
    short_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    def step(sole, landing):
        append_mode(plan, **{sole: free})
        append_mode(plan, **{sole: landing})

    # Pick up the box before approaching the near edge.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=free)
    walk(plan, 3)

    # Climb with the box, then advance both feet on the tabletop.
    step("right_sole", short_top)
    step("left_sole", short_top)
    step("right_sole", short_top)
    step("left_sole", short_top)

    # The later floor-level regrasp constrains this placement to be
    # reachable from the far edge. Keep the box fixed throughout descent.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=free, right_ee=free)
    step("right_sole", short_top)
    step("left_sole", short_top)

    append_mode(plan, left_ee=short_top)
    append_mode(plan, right_ee=short_top)
    step("right_sole", floor)
    step("left_sole", floor)

    # Keep the left brace until the right hand has reached the box.
    append_mode(plan, right_ee=free)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, left_ee=free)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, white_box=free)

    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=free, right_ee=free)

    assert all(not c or c[-1] == 1 for seq in plan.values() for c in seq)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
