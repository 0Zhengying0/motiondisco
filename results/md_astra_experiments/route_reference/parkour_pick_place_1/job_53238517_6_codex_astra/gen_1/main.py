"""Parkour 1 route that repositions the supported box with a single palm."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)
    box_back = (18, 1)

    # Let both feet adjust to the pickup before fixing either wrist pose.
    walk(plan, 2)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, white_box=())

    walk(plan, 2)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=low_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=low_top)
    walk(plan, 2)

    # Stage at the outgoing edge. The upcoming floor landing and regrasp
    # constrain where the solver can put the box and the trailing foot.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=low_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor)

    # Recover the load in double support, with one foot on each level.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=floor)

    walk(plan, 6)
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_back)
    append_mode(plan, left_ee=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
    walk(plan, 2)
    return plan
# EVOLVE-BLOCK-END

from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    scene = get_default_scene()
    return generate_contact_plan(scene), scene
