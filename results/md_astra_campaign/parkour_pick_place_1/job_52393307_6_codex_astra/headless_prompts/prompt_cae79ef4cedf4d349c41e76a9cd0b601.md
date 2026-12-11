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

    grip_box = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release_box = {"left_ee": (), "right_ee": ()}
    lift_box = {"white_box": ()}

    # Each pair gives a contact change and the number of floor steps
    # to take while maintaining the resulting hand and object contacts.
    phases = [
        (grip_box, 0),
        (lift_box, 6),
        ({"white_box": (6, 1, 1)}, 0),
        (release_box, 0),
        ({"right_ee": (3, 1)}, 0),
        ({"right_ee": ()}, 0),
        (grip_box, 0),
        (lift_box, 10),
        ({"white_box": (6, 1, 1)}, 0),
        (release_box, 0),
        ({"left_ee": (12, 1)}, 0),
        ({"left_ee": ()}, 0),
        (grip_box, 0),
        (lift_box, 2),
        ({"white_box": (6, 8, 1)}, 0),
        (release_box, 2),
    ]

    walk(plan, 2)
    for contact_changes, floor_steps in phases:
        append_mode(plan, **contact_changes)
        if floor_steps:
            walk(plan, floor_steps)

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

    grip_box = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release_box = {"left_ee": (), "right_ee": ()}
    lift_box = {"white_box": ()}

    # Each pair gives a contact change and the number of floor steps
    # to take while maintaining the resulting hand and object contacts.
    phases = [
        (grip_box, 0),
        (lift_box, 6),
        ({"white_box": (6, 1, 1)}, 0),
        (release_box, 0),
        ({"right_ee": (3, 1)}, 0),
        ({"right_ee": ()}, 0),
        (grip_box, 0),
        (lift_box, 5),
        ({"white_box": (6, 2, 1)}, 0),
        (release_box, 5),
        ({"right_ee": (4, 1)}, 0),
        ({"right_ee": ()}, 0),
        (grip_box, 0),
        (lift_box, 6),
        ({"white_box": (6, 8, 1)}, 0),
        (release_box, 2),
    ]

    walk(plan, 2)
    for contact_changes, floor_steps in phases:
        append_mode(plan, **contact_changes)
        if floor_steps:
            walk(plan, floor_steps)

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
