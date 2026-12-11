# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    walk(plan, 2)

    # Brace on the table and climb into split support at its near edge.
    append_mode(plan, left_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(14, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(2, 1))

    # Take the exposed -X face first, then move the bracing hand to +X.
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(16, 1))

    # Lift the crate with both hands as the right foot unloads it.
    append_mode(plan, right_sole=(), crate=())
    append_mode(plan, right_sole=(2, 1))
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition on the table before climbing the placed crate.
    walk(plan, 2)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(14, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(14, 1))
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