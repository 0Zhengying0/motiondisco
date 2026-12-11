# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene):
    plan = {key: list(seq) for key, seq in get_initial_mode().items()}

    # Grasp the opposite sides, lift and carry to the table.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    append_mode(plan, right_sole=())
    append_mode(plan, left_sole=(), right_sole=(1, 1))
    append_mode(plan, left_sole=(1, 1), right_sole=())
    append_mode(plan, right_sole=(1, 1))

    # Set the crate on the table and brace the tabletop before stepping up.
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, left_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=(2, 1))

    # Reposition explicitly on the tabletop and step onto the fixed crate.
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, right_sole=())
    append_mode(plan, left_sole=(), right_sole=(2, 1))
    append_mode(plan, left_sole=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(14, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(14, 1))

    # Reach the banana one hand at a time.
    append_mode(plan, right_ee=(11, 1))
    append_mode(plan, left_ee=(9, 1))
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
