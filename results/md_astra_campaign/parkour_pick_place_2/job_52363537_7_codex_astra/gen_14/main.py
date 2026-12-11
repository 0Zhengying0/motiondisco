# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Pick up the box and stage it on the short table.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Regrasp from the negative-y side using the solved approach.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=())
    walk(plan, 4)

    # Keep the double-support stance at mode 23, then continue carrying.
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))

    # Transfer the left palm to the table while the right palm stays
    # on the box's negative-y face for the supported push.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=(11, 1))
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
