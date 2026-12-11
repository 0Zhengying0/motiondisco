# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the open front and grip opposite sides before moving the box.
    walk(plan, 3)
    append_mode(plan, left_ee=(27, 1), right_ee=(29, 1))

    # Allow the box to slide out from under the top. End in double support
    # and stop the box on the floor before starting the lift.
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 3)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, white_box=())

    # Keep both hands on the box until its bottom rests on the tabletop.
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Face 30 faces the robot. A push here can move the supported box in +X.
    append_mode(plan, right_ee=(30, 1))
    append_mode(plan, white_box=(6, 2, 2))
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, right_ee=())
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
