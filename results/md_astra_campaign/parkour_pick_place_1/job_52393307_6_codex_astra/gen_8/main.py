# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release = {"left_ee": (), "right_ee": ()}

    # Each phase applies its contact change before taking its walking steps.
    phases = [
        (grasp, 0),
        ({"white_box": ()}, 4),
        ({"white_box": (6, 2, 1)}, 0),
        (release, 0),

        # The box rests while the feet reposition along the +Y side.
        ({"right_ee": (3, 1)}, 2),
        ({"right_ee": (), "left_ee": (15, 1)}, 0),
        ({"right_ee": (17, 1)}, 0),

        # Carry from the side of the short table to the tall table.
        ({"white_box": ()}, 7),
        ({"white_box": (6, 8, 1)}, 0),
        (release, 0),
    ]

    for updates, steps in phases:
        append_mode(plan, **updates)
        if steps:
            walk(plan, steps)

    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
