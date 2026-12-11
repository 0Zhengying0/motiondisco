# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    short_top = (2, 1)
    tall_top = (8, 1)

    def carry_box(destination: Tuple[int, int], steps: int) -> None:
        append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
        append_mode(plan, white_box=())
        walk(plan, steps)
        if destination == tall_top:
            walk(plan, 2)
        append_mode(plan, white_box=(6, *destination))
        append_mode(plan, left_ee=(), right_ee=())

    def climb_short_table() -> None:
        append_mode(plan, left_ee=short_top, right_ee=short_top)
        append_mode(plan, right_sole=())
        # Plant the lead foot before lifting the trailing foot.
        append_mode(plan, right_sole=short_top)
        append_mode(plan, left_sole=())
        append_mode(plan, left_sole=short_top)
        append_mode(plan, left_ee=(), right_ee=())

    carry_box(short_top, steps=3)
    climb_short_table()
    walk(plan, 2)
    carry_box(tall_top, steps=3)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene