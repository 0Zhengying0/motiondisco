# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table = (2, 1)
    crate_top = (14, 1)
    crate_on_table = (6, 2, 1)

    def keyframe(**targets: Tuple) -> None:
        """Reach the requested contacts, inserting a release before a transfer."""
        changes = {
            ch: target for ch, target in targets.items()
            if plan[ch][-1] != target
        }
        releases = {
            ch: free for ch, target in changes.items()
            if plan[ch][-1] and target
        }
        if releases:
            append_mode(plan, **releases)
        if changes:
            append_mode(plan, **changes)

    # The crate starts within reach. Secure both sides before lifting it.
    keyframe(left_ee=(15, 1), right_ee=(17, 1))
    keyframe(crate=free)
    walk(plan, 5)
    keyframe(crate=crate_on_table)

    # Switching the hands to the near tabletop edge releases the crate only
    # after placement. Both hands stay planted throughout the high step.
    keyframe(left_ee=table, right_ee=table)
    keyframe(left_sole=table)
    keyframe(right_sole=table)
    keyframe(left_ee=free, right_ee=free)

    # Reposition with both hands free. Brace on the crate for the right
    # foot's ascent, then unload the hand while both feet have support.
    walk(plan, 5)
    keyframe(left_ee=crate_top)
    keyframe(right_sole=crate_top)
    keyframe(left_ee=free)
    keyframe(left_sole=crate_top)

    # The right foot has been planted longest. Establish the right-hand
    # contact first and keep it through the left-hand reach.
    keyframe(right_ee=(11, 1))
    keyframe(left_ee=(9, 1))

    assert all(not c or c[-1] == 1 for seq in plan.values() for c in seq)
    assert all(len(seq) == len(plan["crate"]) <= 50 for seq in plan.values())
    assert all(left or right for left, right in zip(plan["left_sole"], plan["right_sole"]))
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene