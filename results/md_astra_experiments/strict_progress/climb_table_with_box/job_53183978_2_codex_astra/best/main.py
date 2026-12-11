# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table_top = (2, 1)
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}

    # Pick up the box before approaching the near edge at x = 0.65.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))

    # Transfer each hand to the tabletop while the table carries the box.
    for hand in ("left_ee", "right_ee"):
        append_mode(plan, **{hand: ()})
        append_mode(plan, **{hand: table_top})

    # Both palms bear weight while the trailing foot leaves the floor
    # and the leading foot clears the table edge.
    append_mode(plan, right_sole=())
    append_mode(plan, left_sole=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, left_sole=table_top)

    # Reposition on the tabletop before committing to the final grasp.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
