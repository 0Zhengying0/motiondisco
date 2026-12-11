"""Parkour 1 route that repositions the supported box with a single palm."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {key: list(seq) for key, seq in get_initial_mode().items()}
    floor, low_top = (1, 1), (2, 1)
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Carry the box onto the low table and reposition both feet on top.
    for i in range(12):
        support = floor if i < 5 else low_top
        if i % 2:
            append_mode(plan, left_sole=(), right_sole=support)
        else:
            append_mode(plan, left_sole=support, right_sole=())
    append_mode(plan, left_sole=low_top, right_sole=low_top)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    append_mode(plan, left_ee=low_top)

    # Plant the right foot on the far floor before lifting the left.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=floor)

    append_mode(plan, left_ee=(), right_ee=(17, 1))
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=())
    walk(plan, 6)

    # Keep the left palm in contact until the right palm reaches the rear face.
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, left_ee=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
    walk(plan, 2)
    return plan
# EVOLVE-BLOCK-END

from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    scene = get_default_scene()
    return generate_contact_plan(scene), scene