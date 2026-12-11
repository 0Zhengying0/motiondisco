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
"""Parkour 1 route that repositions the supported box with a single palm."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {key: list(seq) for key, seq in get_initial_mode().items()}
    floor, low_top = (1, 1), (2, 1)
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Carry the box over the low table and step down on its far side.
    for i in range(12):
        support = floor if i < 5 else low_top
        if i % 2:
            append_mode(plan, left_sole=(), right_sole=support)
        else:
            append_mode(plan, left_sole=support, right_sole=())
    append_mode(plan, left_sole=low_top, right_sole=low_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor, left_sole=())
    append_mode(plan, left_sole=floor, right_sole=())
    append_mode(plan, right_sole=floor, left_sole=())
    append_mode(plan, left_sole=floor)

    # Approach the high table before placing the box. Keep the left hand on
    # its outer face while it slides towards the goal, then release and settle.
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, right_ee=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=())
    walk(plan, 2)
    return plan
# EVOLVE-BLOCK-END

from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    scene = get_default_scene()
    return generate_contact_plan(scene), scene

```

**PROPOSED CODE:**
```python
"""Parkour 1 route that repositions the supported box with a single palm."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {key: list(seq) for key, seq in get_initial_mode().items()}
    floor, low_top = (1, 1), (2, 1)
    walk(plan, 2)
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, left_ee=(15, 1))
    append_mode(plan, white_box=())

    # Carry the box over the low table and step down on its far side.
    for i in range(12):
        support = floor if i < 5 else low_top
        if i % 2:
            append_mode(plan, left_sole=(), right_sole=support)
        else:
            append_mode(plan, left_sole=support, right_sole=())
    append_mode(plan, left_sole=low_top, right_sole=low_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=floor)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=floor)
    walk(plan, 2)

    # Approach the high table before placing the box. Keep the left hand on
    # its outer face while it slides towards the goal, then release and settle.
    walk(plan, 6)
    append_mode(plan, white_box=(6, 8, 2))
    append_mode(plan, right_ee=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=())
    walk(plan, 2)
    return plan
# EVOLVE-BLOCK-END

from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    scene = get_default_scene()
    return generate_contact_plan(scene), scene
```

Are these codes meaningfully different? Respond with NOVEL or NOT_NOVEL followed by your explanation.
