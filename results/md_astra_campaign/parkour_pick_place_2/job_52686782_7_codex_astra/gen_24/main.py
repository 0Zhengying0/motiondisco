# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Push the box along the short table, then climb up for the final transfer."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Pick up the box by its side faces and stage it on the short table.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Push from the back face while the left hand slides along the table side.
    walk(plan, 4)
    append_mode(plan, left_ee=(3, 2))
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1), left_ee=(), right_ee=())

    # Position for the climb and brace both hands until both feet are on top.
    walk(plan, 3)
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Regrasp from the elevated stance and carry to the adjoining tall table.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
