# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Pick up the box by its opposing lateral faces.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))

    # Keep one hand on the resting box while the other locates the
    # positive-y flank. This gives the walking sequence a lateral waypoint.
    append_mode(plan, right_ee=())
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))

    # Guide the supported box along the tabletop with both hands.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 5)
    append_mode(plan, white_box=(6, 2, 1))

    # Lift across the height change, then use the tall top for the
    # final adjustment before releasing the box in double support.
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 2))
    walk(plan, 2)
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