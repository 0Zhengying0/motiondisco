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

    table_top = (2, 1)
    box_top = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    # Approach the near edge with both feet free to adjust on the floor.
    walk(plan, 2)
    append_mode(plan, right_ee=table_top)

    # Keep the box supported by the floor throughout both step-ups.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)

    # Reach down while the left foot is still on the lower support.
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)

    # Unload the lid before lifting. The right foot supports the transfer.
    append_mode(plan, left_sole=())
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=table_top)

    walk(plan, 2)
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

    table_top = (2, 1)
    box_top = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    # Approach the near edge with both feet free to adjust on the floor.
    walk(plan, 2)
    append_mode(plan, right_ee=table_top)

    # Keep the box supported by the floor throughout both step-ups.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=box_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)

    # Reach down while the left foot is still on the lower support.
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=box_right)

    # Unload the lid before lifting. The right foot supports the transfer.
    append_mode(plan, left_sole=())
    append_mode(plan, white_box=())
    append_mode(plan, left_sole=table_top)

    # Set the box down before repositioning the feet for the final lift.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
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
