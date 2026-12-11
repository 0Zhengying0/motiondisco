# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    left_face = (15, 1)
    right_face = (17, 1)
    short_top = (2, 1)

    # Stage the box and approach the positive-y edge of the short table.
    append_mode(plan, left_ee=left_face, right_ee=right_face)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 5)
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    walk(plan, 3)

    # Keep both palms planted until both soles reach the tabletop.
    append_mode(plan, left_ee=short_top, right_ee=short_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top, left_ee=())

    # Keep the right palm braced until the repositioned right foot lands.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top, right_ee=())
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top)
    append_mode(plan, left_ee=left_face)
    append_mode(plan, right_ee=right_face)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(c[-1] == 1 for seq in plan.values() for c in seq if c)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene