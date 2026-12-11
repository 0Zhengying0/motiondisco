# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
"""
Contact-mode-sequence generator for humanoid loco-manipulation.

Only this one function is evolved by ShinkaEvolve. The notation, the
task, the scene IDs and how plans are judged are described in the
system prompt.

A `contact_mode_seq` is a dict of channels -> list of contact tuples
(one entry per mode). Channels are:

    "left_ee", "right_ee"     : (env_id, contact_type)            or () for free
    "left_sole", "right_sole" : (env_id, contact_type)            or () for free
    "<object_label>"          : (self_id, env_id, contact_type)   or () for free

contact_type: 1 = sticking, 2 = sliding (see the system prompt).
All channels in the dict must have the same length (= number of modes).

Helpers available in this module's namespace (do NOT redefine):

    get_initial_mode() -> Dict[str, List[Tuple]]
        Returns the scene's initial contact mode as a single-mode
        contact_mode_seq (length-1 channel lists). Use this as mode 0
        of your plan and append further modes from there.

    append_mode(plan, **channel_updates) -> None
        Appends one new mode to ``plan``. Channels not mentioned
        keep their previous value.

    walk(plan, n_steps) -> None
        Optional shorthand: appends n_steps alternating steps (right
        foot lifts first), finishing in double support on the same
        surfaces.
"""


def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Lift from the floor and stage the box on the short table.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Walk around the negative-y corner while the box is supported.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 1))
    append_mode(plan, left_ee=(), right_ee=grasp["right_ee"])
    append_mode(plan, left_ee=grasp["left_ee"])

    # Carry from the side until the tall tabletop is within reach.
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 1, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition on the floor while the box supports its own weight.
    walk(plan, 4)
    append_mode(plan, left_ee=(10, 1))
    append_mode(plan, right_ee=grasp["right_ee"])
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=grasp["left_ee"])

    # Lift with both hands and approach from the exposed end.
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(not contact or contact[-1] == 1
               for seq in plan.values() for contact in seq)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene