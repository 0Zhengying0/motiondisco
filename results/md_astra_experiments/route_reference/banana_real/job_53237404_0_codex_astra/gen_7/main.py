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

    def transfer_foot(sole: str, destination: Tuple[int, int]) -> None:
        append_mode(plan, **{sole: free})
        append_mode(plan, **{sole: destination})

    # Carry the crate while its bottom is free. Let the table take its
    # weight before either hand changes contact.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=free)
    walk(plan, 3)
    append_mode(plan, crate=(6, 2, 1))

    # Exchange the side grasps for table braces while both feet are down.
    append_mode(plan, left_ee=free)
    append_mode(plan, left_ee=table_top, right_ee=free)
    append_mode(plan, right_ee=table_top)
    transfer_foot("left_sole", table_top)
    transfer_foot("right_sole", table_top)

    # Reposition on the table before choosing a brace for the crate ascent.
    append_mode(plan, left_ee=free, right_ee=free)
    walk(plan, 2)
    append_mode(plan, left_ee=table_top)
    transfer_foot("right_sole", crate_top)
    append_mode(plan, left_ee=free)
    transfer_foot("left_sole", crate_top)

    # Refine the braced landing while the left foot supports the robot.
    transfer_foot("right_sole", crate_top)

    append_mode(plan, left_ee=(9, 1))
    append_mode(plan, right_ee=(11, 1))

    assert all(
        contact[-1] == 1
        for sequence in plan.values()
        for contact in sequence
        if contact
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