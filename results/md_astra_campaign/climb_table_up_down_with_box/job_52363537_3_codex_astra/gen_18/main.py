# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}
    release = {"left_ee": (), "right_ee": ()}

    # Transfer the load to the tabletop before walking to the +Y edge.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **release)
    walk(plan, 4)

    # Keep one palm fixed while each foot gets a new floor placement.
    # Establish and release the brace with both soles planted.
    append_mode(plan, right_ee=(3, 1))
    walk(plan, 2)
    append_mode(plan, right_ee=())

    # Approach the staged box, carry it clear, and unload before releasing.
    walk(plan, 3)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 6)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, **release)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
