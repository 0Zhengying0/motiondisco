# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    left_grip = {"left_ee": (15, 1)}
    right_grip = {"right_ee": (17, 1)}
    lift = {"white_box": ()}
    release_grip = {"left_ee": (), "right_ee": ()}
    short_table = (6, 2, 1)
    tall_table = (6, 8, 1)

    # Each row starts in double support. Walking preserves the current
    # hand and box contacts, then each update adds one contact mode.
    phases = [
        # Establish both palms while the floor still supports the box.
        (2, [left_grip, right_grip, lift]),
        (3, [{"white_box": short_table}, release_grip]),

        # Use the short table's +Y face as a waypoint around its side.
        (5, [{"right_ee": (3, 2)}]),
        (2, [{"right_ee": ()}]),

        # The tabletop carries the weight while the palm guides the lid.
        (0, [{"right_ee": (14, 1)}, {"white_box": (6, 2, 2)}]),
        (3, [{"white_box": short_table, "right_ee": ()}]),

        # Reposition with both hands free before taking the carrying grasp.
        (3, [left_grip, right_grip, lift]),
        (6, [{"white_box": tall_table}, release_grip]),

        # Leave the box supported while the feet settle at the base target.
        (2, []),
    ]

    for steps, updates in phases:
        if steps:
            walk(plan, steps)
        for contacts in updates:
            append_mode(plan, **contacts)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene