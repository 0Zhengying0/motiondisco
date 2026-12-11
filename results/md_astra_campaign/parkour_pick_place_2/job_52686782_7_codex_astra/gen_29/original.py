# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    short_top = (6, 2, 1)
    tall_top = (6, 8, 1)

    # Preserve the solved prefix through mode 21.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=short_top)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 6)

    # Park the box so both feet can reposition independently of the grasp.
    append_mode(plan, white_box=short_top)
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)

    # From +Y looking toward the box, +X is on the robot's left.
    # The left palm locates the tall table while the right takes the -X face.
    append_mode(plan, left_ee=(9, 1), right_ee=(18, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(16, 1))
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=tall_top)

    # With the load supported, switch to a palm on +Y for the inward push.
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=(6, 8, 2))
    walk(plan, 2)
    append_mode(plan, white_box=tall_top)
    append_mode(plan, left_ee=())

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene