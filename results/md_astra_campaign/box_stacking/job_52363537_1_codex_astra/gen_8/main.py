# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Box, left face, right face, destination top, approach steps,
    # carry walks, and whether to release both hands on touchdown.
    transfers = (
        ("white_box", 15, 17, 20, 2, (2,), False),
        ("green_box", 9, 11, 14, 3, (3, 2), True),
    )
    release = {"left_ee": (), "right_ee": ()}

    for box, left_face, right_face, top, approach, carry_walks, release_on_touch in transfers:
        walk(plan, approach)
        append_mode(plan, left_ee=(left_face, 1), right_ee=(right_face, 1))
        append_mode(plan, **{box: ()})

        # Each walk ends with both feet planted.
        for steps in carry_walks:
            walk(plan, steps)

        touchdown = {box: (6, top, 1)}
        if release_on_touch:
            touchdown.update(release)
        append_mode(plan, **touchdown)
        if not release_on_touch:
            append_mode(plan, **release)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene