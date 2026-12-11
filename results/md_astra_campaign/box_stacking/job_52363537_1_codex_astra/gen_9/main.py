# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def sidestep(leading_sole: str, steps: int) -> None:
        trailing_sole = "right_sole" if leading_sole == "left_sole" else "left_sole"
        feet = (leading_sole, trailing_sole)
        planted = {foot: plan[foot][-1] for foot in feet}

        append_mode(plan, **{leading_sole: ()})
        for step in range(1, steps):
            landing = feet[(step - 1) % 2]
            lifting = feet[step % 2]
            append_mode(plan, **{landing: planted[landing], lifting: ()})
        last_foot = feet[(steps - 1) % 2]
        append_mode(plan, **{last_foot: planted[last_foot]})

    def stack_box(box: str, left_face: int, right_face: int,
                  support_top: int, carry_steps: int) -> None:
        bottom_face = plan[box][-1][0]
        append_mode(plan, left_ee=(left_face, 1), right_ee=(right_face, 1))
        append_mode(plan, **{box: ()})
        sidestep("right_sole", carry_steps)
        append_mode(plan, **{box: (bottom_face, support_top, 1)})
        append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 2)
    stack_box("white_box", 15, 17, support_top=20, carry_steps=2)

    # Green starts 0.70 m to the left of the yellow base.
    sidestep("left_sole", 3)
    stack_box("green_box", 9, 11, support_top=14, carry_steps=3)
    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
