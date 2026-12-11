# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    floor = (1, 1)
    short_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    def grasp_and_lift() -> None:
        append_mode(plan, left_ee=box_left, right_ee=box_right)
        append_mode(plan, white_box=())

    def set_down(surface_id: int) -> None:
        append_mode(plan, white_box=(6, surface_id, 1))
        append_mode(plan, left_ee=(), right_ee=())

    def climb_with_palms() -> None:
        append_mode(plan, left_ee=short_top, right_ee=short_top)
        for sole in ("right_sole", "left_sole"):
            append_mode(plan, **{sole: ()})
            append_mode(plan, **{sole: short_top})
        append_mode(plan, left_ee=(), right_ee=())

    grasp_and_lift()
    walk(plan, 2)
    set_down(short_top[0])

    walk(plan, 5)
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())

    # Match the first two steps of the cached carry through mode 20.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor, left_sole=())

    # Land the left foot beside the planted right foot before unloading.
    append_mode(plan, left_sole=floor)
    set_down(short_top[0])
    climb_with_palms()

    walk(plan, 2)
    grasp_and_lift()
    walk(plan, 3)
    walk(plan, 2)
    set_down(8)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene