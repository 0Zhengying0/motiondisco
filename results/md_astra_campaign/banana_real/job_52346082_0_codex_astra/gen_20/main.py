# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table_top = (2, 1)
    crate_top = (14, 1)

    def apply_phase(*updates: Dict[str, Tuple]) -> None:
        for update in updates:
            append_mode(plan, **update)

    lift_crate = (
        {"left_ee": (15, 1), "right_ee": (17, 1)},
        {"crate": free},
    )
    brace_and_mount_table = (
        {"crate": (6, 2, 1), "left_ee": free},
        {"left_ee": table_top, "right_ee": free},
        {"right_ee": table_top},
        {"right_sole": free},
        {"right_sole": table_top},
        {"left_sole": free},
        {"left_sole": table_top},
        {"left_ee": free, "right_ee": free},
    )
    mount_crate = (
        {"right_sole": free},
        {"right_sole": crate_top},
        {"left_sole": free},
        {"left_sole": crate_top},
    )
    load_left_and_grasp = (
        {"right_sole": free},
        {"right_sole": crate_top},
        {"left_ee": (9, 1), "right_ee": (11, 1)},
    )

    apply_phase(*lift_crate)
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 2))
    walk(plan, 2)
    apply_phase(*brace_and_mount_table)
    walk(plan, 2)
    apply_phase(*mount_crate)
    apply_phase(*load_left_and_grasp)
    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
