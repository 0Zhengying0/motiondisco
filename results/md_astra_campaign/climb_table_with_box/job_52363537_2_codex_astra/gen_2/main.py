# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    box_top = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    # Give both feet a chance to align with the box and the near table edge.
    walk(plan, 2)

    # Brace before loading the small step. Keep the left hand low so the
    # robot can recover the box during the transfer onto the tabletop.
    append_mode(plan, right_ee=table_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)

    # The right foot now supports the robot while the bracing hand changes
    # surfaces. Keep the box grounded until the left foot clears its lid.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, left_sole=())
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=table_top)

    # Replant the leading foot so the final stance can center on the target.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
