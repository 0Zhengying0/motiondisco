# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    short_top = (2, 1)
    tall_top = (8, 1)
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release = {"left_ee": (), "right_ee": ()}

    # Stage the box on the short table so both palms can support the climb.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, **release)

    walk(plan, 3)
    append_mode(plan, left_ee=short_top, right_ee=short_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top, left_sole=())
    append_mode(plan, left_sole=short_top)
    append_mode(plan, **release)

    # Reposition before gripping so the hands can meet the same side faces.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 3)

    # Cross the 0.40 m rise with one foot. The other supports the transfer
    # from the short table while the solver places the leading foot and box.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tall_top)
    append_mode(plan, white_box=(6, 8, 1))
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
