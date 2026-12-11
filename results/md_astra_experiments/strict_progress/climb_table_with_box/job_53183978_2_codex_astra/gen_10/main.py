# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def reach_milestone(**targets):
        changes = {
            ch: target
            for ch, target in targets.items()
            if plan[ch][-1] != target
        }
        releases = {
            ch: ()
            for ch, target in changes.items()
            if plan[ch][-1] and target and plan[ch][-1][:-1] != target[:-1]
        }
        if releases:
            append_mode(plan, **releases)
        if changes:
            append_mode(plan, **changes)

    table_top = (2, 1)
    box_top = (8, 1)

    # The double-support pause between approach pairs reproduces the repair probe.
    walk(plan, 2)
    walk(plan, 2)

    reach_milestone(left_ee=table_top, right_ee=table_top)
    reach_milestone(left_sole=box_top)
    reach_milestone(right_sole=table_top)

    # Keep one hand braced until the other has secured the left box face.
    reach_milestone(left_ee=(9, 1))
    reach_milestone(right_ee=(11, 1))

    # The right foot supports the robot while the hands lift the unloaded box.
    reach_milestone(left_sole=())
    reach_milestone(white_box=())
    reach_milestone(left_sole=table_top)

    walk(plan, 2)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene