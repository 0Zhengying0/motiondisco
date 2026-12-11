# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the positive-y end of table_short1 with both hands free.
    walk(plan, 6)

    # Face 3 is the outer (+y) face. Sliding leaves the solver free to
    # advance the right hand along x as the feet move past the table.
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())

    # Return toward the centerline and finish in double support.
    walk(plan, 6)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
