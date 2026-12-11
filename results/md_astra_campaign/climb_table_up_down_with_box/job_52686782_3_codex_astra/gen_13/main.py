# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Stage the box on the table, reposition it, and lower it on the far side."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Lift the box onto the tabletop.
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Round the positive-y end and reach the far (+x) face of the table.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())
    walk(plan, 3)
    append_mode(plan, right_ee=(4, 1))
    append_mode(plan, right_ee=())

    # Keep the palm fixed to the lid while the box slides on the tabletop.
    append_mode(plan, right_ee=(8, 1))
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))

    # From the positive-y end, the left hand can take +x and the right -x.
    append_mode(plan, left_ee=(10, 1), right_ee=())
    append_mode(plan, right_ee=(12, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 1, 1))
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