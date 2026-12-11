# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    crate_top = (14, 1)

    def step_onto(sole: str, surface: Tuple[int, int]) -> None:
        # The other sole stays planted through lift and touchdown.
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: surface})

    # Approach in double-support-ready stance, then take the load with both hands.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 3)
    append_mode(plan, crate=(6, 2, 1))

    # Transfer the hands from the supported crate to the tabletop in sequence.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=table_top, right_ee=())
    append_mode(plan, right_ee=table_top)
    step_onto("left_sole", table_top)
    step_onto("right_sole", table_top)

    # Free the hands so their sticking contacts do not pin the tabletop approach.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 3)

    # Brace on the crate for the first step, then free the hand before standing up.
    append_mode(plan, left_ee=crate_top)
    step_onto("right_sole", crate_top)
    append_mode(plan, left_ee=())
    step_onto("left_sole", crate_top)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))

    assert all(
        contact[-1] == 1
        for seq in plan.values()
        for contact in seq
        if contact
    )
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
