# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    from math import ceil, hypot

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Nominal floor stances 0.5 m back from each box center along x.
    # These determine step counts. The solver chooses actual foot positions.
    stance = (0.0, 0.0)
    stack_stance = (0.10, -0.35)

    def walk_to(target):
        nonlocal stance
        distance = hypot(target[0] - stance[0], target[1] - stance[1])
        if distance > 0.0:
            walk(plan, ceil(distance / 0.4) + 1)
        stance = target

    # Each placement makes the carried box's top the next support surface.
    support_top = 20  # yellow top
    layers = (
        # Object, pickup stance, left face, right face, top face
        ("white_box", (0.10, 0.04), 15, 17, 14),
        ("green_box", (0.10, 0.35), 9, 11, 8),
    )

    for box, pickup_stance, left_face, right_face, top_face in layers:
        walk_to(pickup_stance)
        append_mode(plan, left_ee=(left_face, 1), right_ee=(right_face, 1))
        append_mode(plan, **{box: ()})

        walk_to(stack_stance)
        append_mode(plan, **{box: (6, support_top, 1)})
        append_mode(plan, left_ee=(), right_ee=())
        support_top = top_face

    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
