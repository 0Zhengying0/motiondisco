# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Approach the outside of table_short1, whose outer face is at y = 1.50.
    walk(plan, 7)

    # The face spans x = 0.65 to 1.35. Sliding leaves the hand free to
    # advance along it as the feet carry the base past the table.
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 4)

    # Release in double support so the base can turn back toward y = 0.
    append_mode(plan, right_ee=())
    walk(plan, 7)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
