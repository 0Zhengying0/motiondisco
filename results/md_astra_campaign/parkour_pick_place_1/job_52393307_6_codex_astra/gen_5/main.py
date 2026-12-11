# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
>>>>>>> REPLACE
<<<<<<< SEARCH
    # Budget travel around the short table using its footprint and 0.35 m
    # of clearance. The mirrored route has the same length.
    clearance = 0.35
    bypass_y = 0.70 + clearance
    route = [
        (-1.70, 0.0),
        (-1.05 - clearance, bypass_y),
        (-0.35 + clearance, bypass_y),
        (0.70, 0.0),
    ]
    step_count = 0
    for (x0, y0), (x1, y1) in zip(route, route[1:]):
        step_count += ceil(hypot(x1 - x0, y1 - y0) / 0.4) + 1

    walk(plan, step_count)
=======
    # Move close enough to set the box down within reach from either end.
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Round the near corner, then follow the +Y edge with the right hand.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())

    # Round the far corner before taking the load off the short table.
    walk(plan, 4)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # The box starts 0.4 m ahead of the base. Secure both sides before lifting.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Budget travel around the short table using its footprint and 0.35 m
    # of clearance. The mirrored route has the same length.
    clearance = 0.35
    bypass_y = 0.70 + clearance
    route = [
        (-1.70, 0.0),
        (-1.05 - clearance, bypass_y),
        (-0.35 + clearance, bypass_y),
        (0.70, 0.0),
    ]
    step_count = 0
    for (x0, y0), (x1, y1) in zip(route, route[1:]):
        step_count += ceil(hypot(x1 - x0, y1 - y0) / 0.4) + 1

    walk(plan, step_count)

    # Transfer the load to the tall table before opening the grasp.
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