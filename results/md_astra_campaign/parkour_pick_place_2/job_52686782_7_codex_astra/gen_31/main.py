# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Keep the prefix that solved through mode 25.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 10)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 6)

    # Brace on the short table and keep the right palm down through the climb.
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_ee=())
    append_mode(plan, left_sole=(2, 1))

    # Transfer one hand at a time from the tabletop to the box.
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))

    # Keep the box stationary while the right hand moves to its rear face.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(18, 1))

    # Push toward +X with the weight on the tall table. Let the feet
    # reposition while the bottom slides, then settle before releasing.
    append_mode(plan, left_ee=(), white_box=(6, 8, 2))
    walk(plan, 2)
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
