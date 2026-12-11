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

    def milestone(**targets):
        changes = {
            ch: target
            for ch, target in targets.items()
            if plan[ch][-1] != target
        }
        releases = {
            ch: free
            for ch, target in changes.items()
            if plan[ch][-1] and target
        }
        if releases:
            append_mode(plan, **releases)
        if changes:
            append_mode(plan, **changes)

    # The crate starts within reach. Secure it before lifting or walking.
    milestone(left_ee=(15, 1), right_ee=(17, 1))
    milestone(crate=free)
    walk(plan, 3)
    milestone(crate=(6, 2, 1))
    milestone(left_ee=free, right_ee=free)

    # Give the feet room to approach the exposed table edge.
    walk(plan, 2)
    milestone(left_ee=table_top, right_ee=table_top)
    milestone(left_sole=table_top)
    milestone(right_sole=table_top)
    milestone(left_ee=free, right_ee=free)

    # Reposition on the table before reaching for the crate brace.
    walk(plan, 2)
    milestone(left_ee=crate_top)
    milestone(right_sole=crate_top)
    milestone(left_ee=free)
    milestone(left_sole=crate_top)

    # Both feet now carry the robot at grasp height.
    milestone(left_ee=(9, 1), right_ee=(11, 1))

    assert all(
        contact[-1] == 1
        for seq in plan.values()
        for contact in seq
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
