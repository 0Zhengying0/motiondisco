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
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}

    # Establish the grasp in double support and lift before advancing.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))

    # Schedule hand contacts on the walking modes. The box stays planted
    # throughout the crossing, including the final double-support grasp.
    first_step = len(plan["left_sole"])
    walk(plan, 11)
    landing = len(plan["left_sole"]) - 1
    for mode in range(first_step, landing):
        step = mode - first_step + 1
        plan["left_ee"][mode] = ()
        plan["right_ee"][mode] = (3, 1) if step == 6 else ()

    # Both hands have re-established their original grasp at landing.
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 1, 1))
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
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}

    # Set the left palm at landing, then close the opposing grasp before lifting.
    walk(plan, 2)
    plan["left_ee"][-1] = grasp["left_ee"]
    append_mode(plan, right_ee=grasp["right_ee"])
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 2, 1))

    # Schedule hand contacts on the walking modes. The box stays planted
    # throughout the crossing, including the final double-support grasp.
    first_step = len(plan["left_sole"])
    walk(plan, 11)
    landing = len(plan["left_sole"]) - 1
    for mode in range(first_step, landing):
        step = mode - first_step + 1
        plan["left_ee"][mode] = ()
        plan["right_ee"][mode] = (3, 1) if step == 6 else ()

    # Both hands have re-established their original grasp at landing.
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 1, 1))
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
