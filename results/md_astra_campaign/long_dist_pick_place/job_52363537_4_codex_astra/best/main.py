# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Each entry pairs the steps before a contact change with that change.
    phases = (
        (2, {"left_ee": (9, 1), "right_ee": (11, 1)}),
        (0, {"yellow_box": ()}),
        (6, {"yellow_box": (6, 2, 2)}),
        (0, {"yellow_box": (6, 2, 1)}),
        (0, {"left_ee": (), "right_ee": ()}),
    )

    for steps_before, contact_updates in phases:
        if steps_before:
            walk(plan, steps_before)
            # Apply the contact change in the final double-support mode.
            for channel, contact in contact_updates.items():
                plan[channel][-1] = contact
        else:
            append_mode(plan, **contact_updates)

    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene