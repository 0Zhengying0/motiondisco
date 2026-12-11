# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the crate and establish both grips before lifting.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())

    # Allow short carrying steps so the crate can be set beneath the banana.
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the near table edge with free hands, then plant both palms.
    walk(plan, 2)
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))

    # Transfer weight to the palms and tuck the legs before landing.
    append_mode(plan, right_sole=())
    append_mode(plan, left_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=(2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition on the tabletop and climb the final 0.30 m.
    walk(plan, 2)
    for sole in ("right_sole", "left_sole"):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: (14, 1)})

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