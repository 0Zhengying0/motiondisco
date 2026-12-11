# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Each transfer specifies the box, its two side faces, the destination
    # top face, and the step budgets for approach and carry.
    transfers = (
        ("white_box", 15, 17, 20, 2, 2),
        ("green_box", 9, 11, 14, 3, 3),
    )

    for box, left_face, right_face, support_top, approach, carry in transfers:
        walk(plan, approach)
        append_mode(plan, left_ee=(left_face, 1), right_ee=(right_face, 1))

        # Lift in double support before taking the first loaded step.
        append_mode(plan, **{box: ()})
        walk(plan, carry)

        # Both feet are planted for set-down. Release only after the
        # bottom face has established sticking contact with the stack.
        append_mode(plan, **{box: (6, support_top, 1)})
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
