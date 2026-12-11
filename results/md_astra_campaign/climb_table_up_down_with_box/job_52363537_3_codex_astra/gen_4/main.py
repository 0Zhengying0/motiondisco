# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}
    release = {"left_ee": (), "right_ee": ()}
    lift = {"white_box": ()}
    on_table = {"white_box": (6, 2, 1)}
    on_floor = {"white_box": (6, 1, 1)}

    # Each step count is the walking allowance BEFORE its contact change.
    phases = [
        (0, grasp),
        (0, lift),
        (2, on_table),
        (0, release),

        # Reach the +Y side, then follow it toward the far (+X) corner.
        (4, {"right_ee": (3, 2)}),
        (4, {"right_ee": ()}),
        (3, {"right_ee": (4, 1)}),
        (0, {"right_ee": ()}),

        # Pick up from the far side and make room to lower the box.
        (2, grasp),
        (0, lift),
        (3, on_floor),
        (0, release),
    ]

    for steps, updates in phases:
        if steps:
            walk(plan, steps)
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
