# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    floor = (1, 1)
    low_top = (2, 1)
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    def step_to(sole, support):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: support})

    # Pick from the floor and approach the near edge with the box lifted.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))

    # Transfer the hands from the box to the tabletop before the high step.
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    step_to("right_sole", low_top)
    step_to("left_sole", low_top)

    # Release the near-edge handholds so both feet can advance on top.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)

    # Establish a fresh brace for the descent. Leave the box on the table
    # until the leading foot has landed and the trailing foot is still high.
    append_mode(plan, left_ee=low_top)
    step_to("right_sole", floor)
    append_mode(plan, left_ee=(), right_ee=grasp["right_ee"])
    append_mode(plan, left_ee=grasp["left_ee"])
    append_mode(plan, white_box=())
    step_to("left_sole", floor)

    # Carry to the target before committing the box to its final position.
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(
        contact == () or contact[-1] == 1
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
