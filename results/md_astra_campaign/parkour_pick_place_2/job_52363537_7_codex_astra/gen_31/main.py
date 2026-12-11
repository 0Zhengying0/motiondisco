# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    short_top = 2
    tall_top = 8

    def transfer_box(approach_steps: int, carry_steps: int, destination: int) -> None:
        walk(plan, approach_steps)
        append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
        append_mode(plan, white_box=())
        walk(plan, carry_steps)
        append_mode(plan, white_box=(6, destination, 1))
        append_mode(plan, left_ee=(), right_ee=())

    def climb_to_short_table() -> None:
        tabletop = (short_top, 1)
        walk(plan, 3)
        append_mode(plan, left_ee=tabletop, right_ee=tabletop)
        append_mode(plan, right_sole=())
        append_mode(plan, right_sole=tabletop, left_sole=())
        append_mode(plan, left_sole=tabletop)
        append_mode(plan, left_ee=(), right_ee=())

    transfer_box(approach_steps=2, carry_steps=4, destination=short_top)
    climb_to_short_table()
    transfer_box(approach_steps=2, carry_steps=3, destination=tall_top)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene