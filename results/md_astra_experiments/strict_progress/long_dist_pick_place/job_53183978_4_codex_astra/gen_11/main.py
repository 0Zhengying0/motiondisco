# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Slide the box to the table, lift it, and slide it into place."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    append_mode(plan, yellow_box=(6, 1, 2))
    walk(plan, 6)

    # Both soles are planted while the hands carry the box up to the table.
    append_mode(plan, yellow_box=())
    append_mode(plan, yellow_box=(6, 2, 2))

    # Keep both hands on the box while the tabletop supports the final slide.
    walk(plan, 2)
    append_mode(plan, yellow_box=(6, 2, 1), left_ee=(), right_ee=())

    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
