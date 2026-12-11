# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def waypoint(**targets):
        """Reach the requested contacts, releasing changed faces first."""
        changes = {
            ch: target
            for ch, target in targets.items()
            if plan[ch][-1] != target
        }
        releases = {
            ch: ()
            for ch, target in changes.items()
            if plan[ch][-1] and target
        }
        if releases:
            append_mode(plan, **releases)
        if changes:
            append_mode(plan, **changes)

    table_top = (2, 1)
    crate_top = (14, 1)
    crate_left = (15, 1)
    crate_right = (17, 1)

    # Approach in double support before taking the load off the floor.
    walk(plan, 2)
    waypoint(left_ee=crate_left, right_ee=crate_right)
    waypoint(crate=())
    walk(plan, 2)
    waypoint(crate=(6, 2, 1))

    # Transfer both hands to the near edge of the table. Keep both braces
    # for the high first step, then free the left arm for the trailing step.
    waypoint(left_ee=table_top, right_ee=table_top)
    waypoint(left_sole=table_top)
    waypoint(left_ee=())
    waypoint(right_sole=table_top)
    waypoint(right_ee=())

    # Adjust the stance on the table before reaching for the crate brace.
    walk(plan, 2)
    waypoint(left_ee=crate_left)
    waypoint(right_sole=crate_top)
    waypoint(left_ee=())
    waypoint(left_sole=crate_top)

    waypoint(left_ee=(9, 1), right_ee=(11, 1))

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
