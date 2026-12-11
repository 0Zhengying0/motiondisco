# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Preserve the solved prefix through the second carry.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 7)
    append_mode(plan, white_box=(6, 1, 1))

    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))

    append_mode(plan, white_box=())
    walk(plan, 7)

    # Localize the floor pickup near the x=0.905 face of the tall table.
    # The box rests on the floor throughout the right-hand exchange.
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(12, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))

    # Lift in double support, then let each foot adjust before set-down.
    append_mode(plan, white_box=())
    walk(plan, 2)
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