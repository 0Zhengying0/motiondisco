# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    crate_top = (14, 1)

    def transfer_foot(sole, destination):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: destination})

    # Carry the crate to the near edge using the previously feasible approach.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 3)

    # Let the table bear the load while both hands guide the crate into place.
    append_mode(plan, crate=(6, 2, 2))
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1))

    # Transfer the grip to the table, keeping one hand planted throughout.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=table_top)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=table_top)

    transfer_foot("right_sole", table_top)
    transfer_foot("left_sole", table_top)
    append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 2)
    transfer_foot("right_sole", crate_top)
    transfer_foot("left_sole", crate_top)

    append_mode(plan, left_ee=(9, 1))
    append_mode(plan, right_ee=(11, 1))
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene