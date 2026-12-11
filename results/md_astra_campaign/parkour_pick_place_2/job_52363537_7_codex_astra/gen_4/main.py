# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release = {"left_ee": free, "right_ee": free}

    # Each phase starts in double support. Walking preserves the current
    # hand and box contacts until the next manipulation begins.
    phases = (
        # Pick up the box before approaching the short table.
        (0, (grasp, {"white_box": free})),
        # Stage the box so both hands can release during repositioning.
        (3, ({"white_box": (6, 2, 1)}, release)),
        # Approach the negative-y side. Establish the right-hand grasp
        # while the left hand can still use the table for support.
        (4, (
            {"left_ee": (5, 1)},
            {"right_ee": (17, 1)},
            {"left_ee": free},
            {"left_ee": (15, 1)},
            {"white_box": free},
        )),
        # Carry the box past the corner and set it on the tall table.
        (4, ({"white_box": (6, 8, 1)}, release)),
    )

    for steps, transitions in phases:
        if steps:
            walk(plan, steps)
        for updates in transitions:
            append_mode(plan, **updates)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
