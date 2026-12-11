# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}

    def walk_and_settle(steps, on_step=None, **on_settle):
        """Apply contact changes during alternating steps and at double support."""
        events = {} if on_step is None else on_step
        for step in range(1, steps + 1):
            if step % 2:
                feet = {"left_sole": floor, "right_sole": ()}
            else:
                feet = {"left_sole": (), "right_sole": floor}
            append_mode(plan, **feet, **events.get(step, {}))
        append_mode(plan, left_sole=floor, right_sole=floor, **on_settle)

    # Close the grasp with both feet planted, then lift before advancing.
    walk_and_settle(2, **grasp)
    append_mode(plan, white_box=())
    walk_and_settle(2, white_box=(6, 2, 1))

    # Leave the box supported while rounding the +Y end. Keep the right
    # hand on the side face for five steps, then free it for the far grasp.
    walk_and_settle(
        13,
        on_step={
            1: {"left_ee": (), "right_ee": ()},
            5: {"right_ee": (3, 2)},
            10: {"right_ee": ()},
        },
        **grasp,
    )

    append_mode(plan, white_box=())
    walk_and_settle(3, white_box=(6, 1, 1))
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