# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    low_top = (2, 1)
    box_on_low = (6, 2, 1)
    box_on_tall = (6, 8, 1)
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    hands_free = {"left_ee": (), "right_ee": ()}

    def transfer(*modes):
        for updates in modes:
            append_mode(plan, **updates)

    def carry_to(support, *walking_bouts):
        transfer(grasp, {"white_box": ()})
        for steps in walking_bouts:
            walk(plan, steps)
        transfer({"white_box": support})

    carry_to(box_on_low, 3)

    # Keep one palm on the staged box until the other reaches the table.
    transfer(
        {"right_ee": ()},
        {"right_ee": low_top, "left_ee": ()},
        {"left_ee": low_top},
    )

    # Both palms support the climb until both soles are on the low table.
    transfer(
        {"right_sole": ()},
        {"left_sole": ()},
        {"right_sole": low_top},
        {"left_sole": low_top},
        hands_free,
    )

    walk(plan, 2)
    carry_to(box_on_tall, 3, 2)
    transfer(hands_free)

    assert all(
        contact[-1] == 1
        for sequence in plan.values()
        for contact in sequence
        if contact
    )
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene