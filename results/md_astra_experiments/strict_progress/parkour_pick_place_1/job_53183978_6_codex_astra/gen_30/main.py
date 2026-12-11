# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Establish each palm separately while the floor supports the box.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Carry to the outboard waypoint. The subsequent side contact lets
    # the solver choose a set-down position relative to the short table.
    walk(plan, 6)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(5, 2))

    # Adjust the stance with the right palm still on the parked box.
    walk(plan, 2)
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=())

    # Carry past the far corner and establish support before letting go.
    walk(plan, 8)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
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