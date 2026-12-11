# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table = (2, 1)
    box_lid = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    walk(plan, 2)

    milestones = [
        {"right_ee": table},
        {"left_ee": table},
        {"left_sole": box_lid},
        {"left_ee": box_left},
        {"right_sole": table},
        {"right_ee": box_right},
        {"left_sole": (), "white_box": ()},
        {"left_sole": table},
    ]

    for updates in milestones:
        releases = {}
        for channel, target in updates.items():
            current = plan[channel][-1]
            if current and target and current[:-1] != target[:-1]:
                releases[channel] = ()

        if releases:
            append_mode(plan, **releases)
        append_mode(plan, **updates)

    # Allow both feet to reposition on the table while carrying the box.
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
