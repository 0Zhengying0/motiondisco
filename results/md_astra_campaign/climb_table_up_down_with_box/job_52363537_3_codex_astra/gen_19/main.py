# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Stage the box on the table and retrieve it from the far side."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def transfer_box(destination_surface: int, carry_steps: int) -> None:
        append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
        append_mode(plan, white_box=())
        walk(plan, carry_steps)
        append_mode(plan, white_box=(6, destination_surface, 1))
        append_mode(plan, left_ee=(), right_ee=())

    def pass_table_edge() -> None:
        walk(plan, 5)
        edge_arrival = len(plan["right_ee"]) - 1
        walk(plan, 6)

        # Touch in double support and slide through the first two departure steps.
        for mode in range(edge_arrival, edge_arrival + 3):
            plan["right_ee"][mode] = (3, 2)

    transfer_box(destination_surface=2, carry_steps=2)
    pass_table_edge()
    transfer_box(destination_surface=1, carry_steps=6)
    return plan

# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene