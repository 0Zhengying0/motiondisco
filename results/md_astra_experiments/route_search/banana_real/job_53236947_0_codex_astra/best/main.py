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
    """Use the crate as the final foothold beneath the banana."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table_top = (2, 1)
    crate_top = (14, 1)

    # Approach in double support before lifting the crate by its sides.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 3)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Keep both hands braced until both soles have reached the table.
    append_mode(plan, left_ee=table_top, right_ee=table_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=table_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the crate and retain the hand brace through right-foot landing.
    walk(plan, 3)
    append_mode(plan, left_ee=crate_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_ee=())
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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