# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    floor = (1, 1)
    low_top = (2, 1)
    box_on_low = (6, 2, 1)
    box_on_tall = (6, 8, 1)
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    hands_free = {"left_ee": (), "right_ee": ()}

    def step_to(sole, surface):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: surface})

    # Approach the box, grasp its opposing sides, and carry it to the low table.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=box_on_low)
    append_mode(plan, **hands_free)

    # Use the tabletop for hand support while each sole changes height.
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    step_to("right_sole", low_top)
    step_to("left_sole", low_top)
    append_mode(plan, **hands_free)

    # Establish a stance for the second pickup, then cross the tabletop.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)

    # Keep the box supported through the first step down. Lift it while
    # the left foot still supports the robot on the upper surface.
    append_mode(plan, white_box=box_on_low)
    step_to("right_sole", floor)
    append_mode(plan, white_box=())
    step_to("left_sole", floor)

    # Finish the floor approach before fixing the box's placement.
    walk(plan, 5)
    append_mode(plan, white_box=box_on_tall)
    append_mode(plan, **hands_free)

    assert all(
        not contact or contact[-1] == 1
        for seq in plan.values()
        for contact in seq
    )
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
