# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Each phase specifies its walking budget and the contact change at arrival.
    outer_table_face = 3  # table_short1, outward-facing side at y = 1.50
    phases = (
        (7, {"right_ee": (outer_table_face, 2)}),
        (4, {"right_ee": ()}),
        (7, {}),
    )

    for steps, arrival_updates in phases:
        walk(plan, steps)
        if arrival_updates:
            append_mode(plan, **arrival_updates)

    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
