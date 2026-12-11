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
    """Carry the box across the short table, staging it for the descent."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    floor = (1, 1)
    tabletop = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 2)

    # Carry the box up, establishing each foothold before lifting the other.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tabletop)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=tabletop)

    # Advance the load before its sticking contact fixes the staging position.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tabletop)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=tabletop)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Adjust both footholds independently of the staged box.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=tabletop)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tabletop)

    # Brace the first drop with both palms, then transfer onto the far floor.
    append_mode(plan, left_ee=tabletop)
    append_mode(plan, right_ee=tabletop)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor)
    append_mode(plan, right_ee=())
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=floor)
    append_mode(plan, left_ee=())

    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(contact[-1] == 1 for seq in plan.values() for contact in seq if contact)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene