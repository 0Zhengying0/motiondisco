# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Keep the box supported while the palm guides it out to the aisle.
    append_mode(plan, right_ee=(14, 1))
    append_mode(plan, white_box=(6, 1, 2))
    walk(plan, 4)

    # The short table's negative-y face locates the first corner.
    # A sliding left palm lets the feet advance along that face.
    append_mode(plan, left_ee=(5, 2))
    walk(plan, 4)
    append_mode(plan, left_ee=())
    walk(plan, 3)

    # Stop the box on the floor within arm's reach of the tall table.
    append_mode(plan, left_ee=(11, 1), white_box=(6, 1, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)

    # Facing inward from negative y, the left hand is on the -x side.
    append_mode(plan, left_ee=(18, 1), right_ee=(16, 1))
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Push inward from the aisle while the tall table carries the load.
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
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