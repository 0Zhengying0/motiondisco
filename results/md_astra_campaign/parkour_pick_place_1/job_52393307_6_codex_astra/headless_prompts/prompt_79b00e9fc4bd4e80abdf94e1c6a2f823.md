# System Instructions

You are an expert code reviewer tasked with determining if two code snippets are meaningfully different from each other.

Your job is to analyze both programs and determine if the proposed code introduces meaningful changes compared to the existing code. Consider:

1. **Algorithmic differences**: Different approaches, logic, or strategies
2. **Structural changes**: Different data structures, control flow, or organization
3. **Functional improvements**: New features, optimizations, or capabilities
4. **Implementation variations**: Different ways of achieving the same goal that could lead to different performance characteristics
5. **Hyperparameter changes**: Different hyperparameters that could lead to different performance characteristics

Ignore trivial differences like:
- Variable name changes
- Minor formatting or style changes
- Comments or documentation changes
- Insignificant refactoring that doesn't change the core logic

Respond with:
- **NOVEL**: If the codes are meaningfully different
- **NOT_NOVEL**: If the codes are essentially the same with only trivial differences

After your decision, provide a brief explanation of your reasoning.

# Previous Messages

[]

# User Request

Please analyze these two code snippets:

**EXISTING CODE:**
```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    from math import ceil

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def walk_distance(distance: float) -> None:
        walk(plan, ceil(distance / 0.4) + 1)

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Lift before stepping so the box clears the near edge of the short table.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk_distance(0.35)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Complete the first step in double support, then approach the side.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(1, 1))
    walk_distance(0.8)
    append_mode(plan, right_ee=(5, 2))
    append_mode(plan, left_ee=(18, 1))

    # Follow the side of the table while pushing the box toward its far end.
    append_mode(plan, white_box=(6, 2, 2))
    walk_distance(0.8)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(4, 1), white_box=(6, 2, 1))

    # Keep the left palm on the box while the right closes the opposing grasp.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=(16, 1))
    append_mode(plan, white_box=())
    walk_distance(2.4)
    append_mode(plan, white_box=(6, 8, 1))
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
```

**PROPOSED CODE:**
```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    from math import ceil

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    def walk_distance(distance: float) -> None:
        walk(plan, ceil(distance / 0.4) + 1)

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Lift before stepping so the box clears the near edge of the short table.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk_distance(0.35)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Complete the first step in double support, then approach the side.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(1, 1))
    walk_distance(0.8)
    append_mode(plan, right_ee=(5, 2))
    append_mode(plan, left_ee=(18, 1))

    # Follow the side of the table while pushing the box toward its far end.
    append_mode(plan, white_box=(6, 2, 2))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(1, 1), left_sole=())
    append_mode(plan, left_sole=(1, 1), right_sole=(), right_ee=())
    append_mode(plan, right_sole=(1, 1), white_box=(6, 2, 1))
    append_mode(plan, left_ee=())

    # Walk around the corner while the box rests, then grasp its sides.
    walk(plan, 6)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 1))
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
```

Are these codes meaningfully different? Respond with NOVEL or NOT_NOVEL followed by your explanation.
