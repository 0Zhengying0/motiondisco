# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)

    # Pick from the floor and bring the box to the short tabletop.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))

    # Round the corner while the box rests. The right palm stays on
    # the negative-y face, which is accessible from the aisle.
    append_mode(plan, left_ee=())
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 2))

    # Guide the supported box along the short table. Both soles step
    # on the floor while the left palm can slide along the table side.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1), left_ee=())

    # Restore the opposing grasp before lifting across the height change.
    append_mode(plan, left_ee=box_left)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 2))

    # The right palm can push inward from the aisle once the box lands.
    append_mode(plan, left_ee=())
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene