# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    side_grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    hands_free = {"left_ee": (), "right_ee": ()}
    short_top = (2, 1)

    # Reproduce the solved approach through mode 21.
    append_mode(plan, **side_grasp)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 6)

    # Stage the box and position the feet for the ascent.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **hands_free)
    walk(plan, 3)

    # Brace the left palm on the supported box and the right on the table.
    append_mode(plan, left_ee=(14, 1), right_ee=short_top)
    for sole in ("right_sole", "left_sole"):
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: short_top})
    walk(plan, 2)
    append_mode(plan, **hands_free)

    # Establish a carrying stance before taking the load off the short table.
    walk(plan, 2)
    append_mode(plan, **side_grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, **hands_free)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene