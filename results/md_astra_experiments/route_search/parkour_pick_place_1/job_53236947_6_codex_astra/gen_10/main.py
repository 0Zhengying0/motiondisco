# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    floor = (1, 1)
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    def transfer_feet(destination: Tuple[int, int], lead: str, trail: str) -> None:
        for sole in (lead, trail):
            append_mode(plan, **{sole: ()})
            append_mode(plan, **{sole: destination})

    # Adjust the pickup stance, then advance with the box lifted. Its single
    # tabletop placement must be reachable from both sides of the crossing.
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Brace for the ascent. Release the near-edge handholds once both soles
    # are on top so their positions do not constrain the tabletop crossing.
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    transfer_feet(low_top, "right_sole", "left_sole")
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 3)

    # Establish a fresh brace at the exit. The box stays supported while
    # both feet descend and reposition for a pickup from the far floor.
    append_mode(plan, left_ee=low_top)
    transfer_feet(floor, "right_sole", "left_sole")
    append_mode(plan, left_ee=())
    walk(plan, 2)

    # Facing back toward the box reverses which face is on each hand's side.
    # Keep both hands attached while turning and approaching the destination.
    append_mode(plan, left_ee=box_right, right_ee=box_left)
    append_mode(plan, white_box=())
    walk(plan, 6)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    mode_count = len(plan["white_box"])
    assert mode_count <= 50
    assert all(len(seq) == mode_count for seq in plan.values())
    assert all(not c or c[-1] == 1 for seq in plan.values() for c in seq)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene