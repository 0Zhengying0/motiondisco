# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Walk around table_short1 and finish with both feet on the far-side floor."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)

    walk(plan, 6)
    append_mode(plan, right_ee=(3, 1))
    walk(plan, 3)

    # Release the hand in the double-support mode that closes the third step.
    plan["right_ee"][-1] = ()

    # The right foot just landed. Start the exit with the left foot in swing.
    for _ in range(3):
        append_mode(plan, left_sole=(), right_sole=floor)
        append_mode(plan, left_sole=floor, right_sole=())
    append_mode(plan, right_sole=floor)

    assert all(contact[-1] == 1 for seq in plan.values() for contact in seq if contact)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene