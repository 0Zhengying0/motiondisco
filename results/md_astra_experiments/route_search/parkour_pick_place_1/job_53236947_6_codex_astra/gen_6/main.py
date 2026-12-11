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
    hands_free = {"left_ee": (), "right_ee": ()}

    def step_sequence(landings):
        """Compile successive foot landings, ending in double support."""
        feet = ("right_sole", "left_sole")
        previous_foot = None
        for index, surface in enumerate(landings):
            swing_foot = feet[index % 2]
            updates = {swing_foot: ()}
            if previous_foot is not None:
                updates[previous_foot] = previous_surface
            append_mode(plan, **updates)
            previous_foot = swing_foot
            previous_surface = surface

        if previous_foot is not None:
            append_mode(plan, **{previous_foot: previous_surface})

    # Adjust the pickup stance, then approach the low table with the box.
    step_sequence([floor] * 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    step_sequence([floor] * 2)
    append_mode(plan, white_box=(6, 2, 1))

    # The table supports the box throughout the braced climb.
    append_mode(plan, **hands_free)
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    step_sequence([low_top, low_top])
    append_mode(plan, **hands_free)

    # Reposition on top, recover the box, and approach the far edge.
    step_sequence([low_top] * 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    step_sequence([low_top] * 2)

    # Keep the grasp through descent and the approach to the tall table.
    step_sequence([floor, floor])
    step_sequence([floor] * 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, **hands_free)

    assert all(
        not contact or contact[-1] == 1
        for sequence in plan.values()
        for contact in sequence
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
