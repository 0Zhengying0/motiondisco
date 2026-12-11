# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table_top = (2, 1)
    crate_top = (14, 1)
    crate_grip = {"left_ee": (15, 1), "right_ee": (17, 1)}
    crate_on_table = (6, 2, 1)

    # Carry the crate to a reachable staging position on the table.
    append_mode(plan, **crate_grip)
    append_mode(plan, crate=free)
    walk(plan, 3)
    append_mode(plan, crate=crate_on_table)
    append_mode(plan, left_ee=free, right_ee=free)

    # Brace on the table through the transfer from floor to tabletop.
    append_mode(plan, left_ee=table_top, right_ee=table_top)
    append_mode(plan, right_sole=free)
    append_mode(plan, right_sole=table_top, left_sole=free)
    append_mode(plan, left_sole=table_top)
    append_mode(plan, left_ee=free, right_ee=free)

    # Approach the staged crate, then guide it along the tabletop.
    walk(plan, 2)
    append_mode(plan, **crate_grip)
    append_mode(plan, crate=(6, 2, 2))
    append_mode(plan, right_sole=free)
    append_mode(plan, crate=crate_on_table, left_ee=free, right_ee=free)

    # Keep the left foot on the table until the right foot lands on the crate.
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_sole=free)
    append_mode(plan, left_sole=crate_top)

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene