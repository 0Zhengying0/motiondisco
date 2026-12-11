# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Walk around the negative-y end of table_short2 with a sliding hand contact."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    walk(plan, 6)
    # Make contact in the double-support mode that ends the approach.
    plan["left_ee"][-1] = (11, 2)

    walk(plan, 4)
    # Release in double support before walking away from the table.
    plan["left_ee"][-1] = ()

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
