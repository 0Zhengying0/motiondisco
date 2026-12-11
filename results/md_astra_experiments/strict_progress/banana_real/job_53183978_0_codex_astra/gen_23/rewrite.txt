# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Grip the floor-supported crate, carry it, and release it on the table.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Plant both palms before transferring the feet from floor to table.
    walk(plan, 2)
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, left_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=(2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition both feet before choosing a new palm contact near the crate.
    walk(plan, 4)
    append_mode(plan, left_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(14, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(14, 1), left_ee=())

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene