# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    floor = (1, 1)
    table = (2, 1)
    crate_top = (14, 1)
    hands_free = {"left_ee": (), "right_ee": ()}

    def traverse(surface, steps, on_departure=None, on_landing=None):
        """Alternate swing feet and synchronize other contacts with the gait."""
        feet = ("right_sole", "left_sole")
        for i in range(steps):
            updates = {feet[i % 2]: ()}
            if i:
                updates[feet[(i - 1) % 2]] = surface
            elif on_departure:
                updates.update(on_departure)
            append_mode(plan, **updates)

        updates = {feet[(steps - 1) % 2]: surface}
        if on_landing:
            updates.update(on_landing)
        append_mode(plan, **updates)

    # Carry the crate from the floor and set it down as the last foot lands.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    traverse(floor, 3, on_landing={"crate": (6, 2, 1)})

    # Leave the crate on the table and approach a clear part of the near edge.
    traverse(
        floor,
        3,
        on_departure=hands_free,
        on_landing={"left_ee": table, "right_ee": table},
    )

    # Keep both hands braced through the transfer from floor to tabletop.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table, left_sole=())
    append_mode(plan, left_sole=table)
    traverse(table, 2, on_departure=hands_free)

    # Transfer onto the supported crate, then close both hands on the banana.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top, left_sole=())
    append_mode(plan, left_sole=crate_top)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene