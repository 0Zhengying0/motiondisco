# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Preserve the solved prefix through mode 16.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 10)

    # Park the box while both hands still support it, then walk to the
    # exposed +Y side of the tall table with both hands free.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 6)
    append_mode(plan, left_ee=(9, 1))

    # From +Y, a robot facing the box has +X on its left. Acquire the
    # -X face first while the left palm still locates the tall table.
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(16, 1))

    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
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
