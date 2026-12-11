# System Instructions

You are a contact planner for a humanoid robot. Given a task and a scene with
labeled surface IDs, you write Python code that builds a contact_mode_seq: a
dictionary describing how the robot's hands (end-effectors, "EEs"), feet
("soles") and the movable objects make and break contact over a sequence of
modes.

# Notation

EEs and soles:   (env_id, contact_type)          or () for free
Objects:         (self_id, env_id, contact_type) or () for free

env_id:          ID of the surface being contacted (see the ID table below)
self_id:         ID of the face on the object itself
contact_type:    1 = sticking: the two surfaces do not move relative to each
                     other
                 2 = sliding: the contact is kept while one surface slides
                     along the other (for example an object pushed across a
                     surface, or a hand or foot sliding along a face).
                     Friction limits the tangential force.
                 Both types are available on every surface in this scene.
                 Switching a contact between 1 and 2 on the same pair of
                 surfaces keeps it; it does not need to pass through ().

A mode is a full snapshot of all active contacts. The channels are left_ee,
right_ee, left_sole, right_sole, and one channel per movable object.

# System properties

- Channels are independent. A single mode may change any number of them.
  A mode that changes no channel is not a valid mode.
- Every channel in the returned dict must have the same length.
- Object channels are passive: they describe the object's own contact with
  a support. An object's support contact breaks when the object is lifted,
  and reappears only when it is placed on, or lands on, a surface. When it
  rests on another object, env_id is that object's face ID.
- EEs may contact environment surfaces as well as object surfaces.
- Soles may likewise be planted on an object's surface as well as on an
  environment surface. That object then acts as the support surface.
- No channel is reserved for a role. EE contacts are not restricted to
  manipulation and sole contacts are not restricted to locomotion; any channel
  may contact any surface within reach, for any purpose, including to add
  support. Nothing requires the two soles to change in the same mode, the two
  EEs to change in the same mode, or any limb to be free while another moves.

# Robot figures (approximate)

Rough values to orient planning. They are not hard limits: the IK and TO
solvers decide what is feasible, and plans near these values may still work.

  step length    about 0.4 m per walking step
  walking steps  count them from the geometry table for every move of the
                 base: at least ceil(distance / 0.4) + 1 steps, the distance
                 measured from the base's xy before the move to about 0.5 m
                 short of the next object or placement. A 2 m trip needs
                 walk(plan, 6); giving it 2-3 steps is the most common
                 reason TO fails (a foot would have to travel 1-2 m).
  base pose      base_xy ~ midpoint of the planted soles' xy positions
                 base_z  ~ support surface z + 0.77
  EE reach       about 0.8 m from the base to the contacted surface
  step height    about 0.45 m between support surfaces; a single 0.9 m
                 step is beyond the robot, use an intermediate surface
  stepping down  a drop of more than about 0.5 m is near the legs' limit;
                 give the solvers at least two walking steps on the upper
                 surface before the step down so they can position the
                 robot at the edge.
  mode duration  the trajectory optimizer allots about 1 s per mode

# Solver rules

- A contact must be released before it touches a different surface, for
  every channel: hands and soles (env_id, t) -> () -> (new_env_id, t), objects
  (self_id, env_id, t) -> () -> (self_id', env_id', t). A direct change is
  rejected without solving.
- A mode says WHICH surfaces touch, not where. The solvers choose foot and
  hand placement and the body path; the plan only decides what must be
  reachable next and in what order. Walking steps give the solver room to
  move: too few steps before a grasp, a placement or a step onto another
  surface is the most common cause of infeasibility.
- The fully expanded plan may have at most 50 modes; longer plans are
  not evaluated.
- Long plans are evaluated window by window from the start. The feedback
  names the first window that fails and the modes before it that are
  solved; those modes are cached, so keep them exactly as they are and
  change the plan from the failing window on. A plan that gets further
  before failing scores higher than one that fails earlier.

# Helpers available in scope

get_initial_mode() -> Dict[str, List[Tuple]]
    Returns the scene's starting mode as a length-1 contact_mode_seq dict.
    Use it as mode 0 of your plan:
        plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    The list(seq) copy is required so each channel is a mutable list the
    helpers can append to.

append_mode(plan, **channel_updates) -> None
    Appends exactly one new mode to `plan`. Any channel not mentioned keeps
    its previous value. Any sequence of contacts can be built from this.

walk(plan, n_steps) -> None
    Optional shorthand for plain stepping. Appends n_steps alternating
    single-support steps (right foot lifts first) and ends in double support
    on the same surfaces the feet started on; it appends n_steps + 1 modes.
    Non-sole channels keep their values throughout. It cannot change the
    support surface. Any other way of moving the feet can be written with
    append_mode.

# Feedback

"IK" below means the kinematic check (KSO). If it finds the expanded plan
infeasible, the evaluator locates the first break. Mode indices start at 0,
where mode 0 is the scene's initial state, and refer to the FULLY EXPANDED
plan:

    "KSO infeasible: first break at mode 20 of 34 (left_ee -> big_box left,
     right_ee -> big_box right); modes 0–19 solve on their own."

Solver feedback then explains that break, per mode and contact, in the plan's
own names: a contact that stays a distance away from the face it should touch
(gap) or is pushed into it, a sticking contact that slides, an object that is
dragged before anything touches it (the next contact is out of reach), a patch
that hangs over a face's edge, two bodies that penetrate each other, an object
resting on the wrong body (with the clearance needed), and for the trajectory
optimizer forces a contact cannot provide (more friction than available,
pulling instead of pushing, tipping over a patch edge) or joint / torque
limits. When every contact works but the goal target is missed, the final
position and the miss distance are reported instead. A repair probe may add
that inserting two walking steps before a given mode made the plan feasible;
that edit is verified. Problems that recur across repeated solves are listed
first; the solver is slightly noisy, so a problem seen in only one solve may
not be a flaw of the plan.

# How this is wired into ShinkaEvolve

Only generate_contact_plan(scene) inside the EVOLVE-BLOCK in initial.py is
mutated by the search. It must return a contact_mode_seq dict in the notation
above, with all channels the same length.

# Approach (a suggestion, not a requirement)

It often helps to decide first what should happen in the world, in whatever
terms the task suggests, and only then derive which contacts must be made and
broken, and in what order. If part of the idea turns out not to be realisable,
rethink the idea rather than force it.

# Output format

Briefly describe your plan, then emit the body of generate_contact_plan(scene).
It must start from get_initial_mode() and return the resulting dict.

# ---- Active task: motiondisco.parkour_pick_place_1/default/place_box_on_table ----

Pick the white box and place it on the elevated table.

# Discrete contact goal
The FINAL mode of your contact_mode_seq must satisfy:
  "white_box": final entry must be (6, 8, 1)  (self_id=6, env_id=8, contact_type=1)

Only plans whose final mode matches every entry above are passed to the IK and TO solvers; any other plan scores 0.

# Goal targets
(goal: box_on_table)

  - robot base final xyz near (0.700, 0.000, 0.788)
  - object 'white_box' final xyz near (1.100, 0.000, 1.265)

  IK solver: the targets must be reached within the tolerance; if no solve with the hard target succeeds, a solve that only pulls toward it is tried, the miss distance is reported and the plan ranks below one that reaches the target.
  TO solver: the targets must be reached within the tolerance; if no solve with the hard target succeeds, a solve that only pulls toward it is tried, the miss distance is reported and the plan ranks below one that reaches the target.

# ---- Scene geometry ----

The scene's initial geometry (meters; xyz is the body centre, half-extents are half the side lengths):
  robot base: xyz=[-1.70, 0.00, 0.77]
  floor (fixed): xyz=[0.00, 0.00, 0.00] (plane)
  table_short (fixed): xyz=[-0.70, 0.00, 0.36] half-extents=[0.35, 0.7, 0.365] (x -1.05..-0.35, y -0.70..0.70, top z 0.73)
  table_tall (fixed): xyz=[1.30, 0.00, 0.56] half-extents=[0.395, 0.395, 0.565] (x 0.91..1.70, y -0.40..0.40, top z 1.13)
  white_box (movable): xyz=[-1.30, 0.00, 0.14] half-extents=[0.133, 0.128, 0.135] (footprint 0.27 x 0.26, height 0.27)

# ---- Active scene surface IDs ----

There are TWO distinct ID spaces in every contact tuple:

  env_id  (global feature index, used in EVERY tuple as the env_id)
  self_id (per-object face index, used only in object channels)

  floor:
    env_id 1   = floor_feat1  (self_id 1)  [surface]
  table_short:
    env_id 2   = table_short_feat1  (self_id 1)  [top]
    env_id 3   = table_short_feat2  (self_id 2)  [left]
    env_id 4   = table_short_feat3  (self_id 3)  [front]
    env_id 5   = table_short_feat4  (self_id 4)  [right]
    env_id 6   = table_short_feat5  (self_id 5)  [back]
    env_id 7   = table_short_feat6  (self_id 6)  [bottom]
  table_tall:
    env_id 8   = table_tall_feat1  (self_id 1)  [top]
    env_id 9   = table_tall_feat2  (self_id 2)  [left]
    env_id 10  = table_tall_feat3  (self_id 3)  [front]
    env_id 11  = table_tall_feat4  (self_id 4)  [right]
    env_id 12  = table_tall_feat5  (self_id 5)  [back]
    env_id 13  = table_tall_feat6  (self_id 6)  [bottom]
  white_box:
    env_id 14  = white_box_feat1  (self_id 1)  [top]
    env_id 15  = white_box_feat2  (self_id 2)  [left]
    env_id 16  = white_box_feat3  (self_id 3)  [front]
    env_id 17  = white_box_feat4  (self_id 4)  [right]
    env_id 18  = white_box_feat5  (self_id 5)  [back]
    env_id 19  = white_box_feat6  (self_id 6)  [bottom]

Face names are directions in the object's own frame: top / bottom = +Z / -Z,
front / back = +X / -X, left / right = +Y / -Y. Planes have a single
`surface` face.

Required channels: "left_ee", "right_ee", "left_sole", "right_sole", "white_box"

The scene's initial mode (use this as mode 0):

    contact_mode_seq = {
        'left_sole' : [(1, 1)],
        'right_sole': [(1, 1)],
        'left_ee'   : [()],
        'right_ee'  : [()],
        'white_box' : [(6, 1, 1)],
    }

Movable objects (each needs its own channel): "white_box"

# ---- Scoring ----

A plan scores 0 unless its final mode matches the discrete contact goal, the IK solver finds the whole plan
feasible and trajectory optimization (TO) then produces a cost.
Feasible plans are ranked by that TO cost: lower constraint violation
and smoother control rank higher. Plans identical to one already
evaluated in this run, and plans over the mode cap, also score 0.

Redesign the program with a different structural approach while potentially using similar core concepts.
Focus on changing the overall architecture, data flow, or program organization.
You MUST respond using a short summary name, description and the full code:

<NAME>
A shortened name summarizing the code you are proposing. Lowercase, no spaces, underscores allowed.
</NAME>

<DESCRIPTION>
Describe the structural changes you are making and how they improve the program's performance, maintainability, or efficiency.
</DESCRIPTION>

<CODE>
```{language}
# The structurally redesigned program here.
```
</CODE>

* Keep the markers "EVOLVE-BLOCK-START" and "EVOLVE-BLOCK-END" in the code.
* Focus on changing the program's structure: modularization, data flow, control flow, or architectural patterns.
* The core problem-solving approach may be similar but organized differently.
* Ensure the same inputs and outputs are maintained.
* Use the <NAME>, <DESCRIPTION>, and <CODE> delimiters to structure your response. It will be parsed afterwards.

# Previous Messages

[]

# User Request

Here are the performance metrics of a set of previously implemented programs:

# Prior programs

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
"""
Contact-mode-sequence generator for humanoid loco-manipulation.

Only this one function is evolved by ShinkaEvolve. The notation, the
task, the scene IDs and how plans are judged are described in the
system prompt.

A `contact_mode_seq` is a dict of channels -> list of contact tuples
(one entry per mode). Channels are:

    "left_ee", "right_ee"     : (env_id, contact_type)            or () for free
    "left_sole", "right_sole" : (env_id, contact_type)            or () for free
    "<object_label>"          : (self_id, env_id, contact_type)   or () for free

contact_type: 1 = sticking, 2 = sliding (see the system prompt).
All channels in the dict must have the same length (= number of modes).

Helpers available in this module's namespace (do NOT redefine):

    get_initial_mode() -> Dict[str, List[Tuple]]
        Returns the scene's initial contact mode as a single-mode
        contact_mode_seq (length-1 channel lists). Use this as mode 0
        of your plan and append further modes from there.

    append_mode(plan, **channel_updates) -> None
        Appends one new mode to ``plan``. Channels not mentioned
        keep their previous value.

    walk(plan, n_steps) -> None
        Optional shorthand: appends n_steps alternating steps (right
        foot lifts first), finishing in double support on the same
        surfaces.
"""


def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """
    Build a contact_mode_seq for the active task — see the system
    prompt for scene-specific goals.

    The body below returns the initial mode unchanged (1 mode, which
    scores 0 since a plan needs at least 2 modes); evolution is
    expected to extend it into a full plan.
    """
    return get_initial_mode()


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene

```

Performance metrics:
Combined score to maximize: 0.00
num_modes: 1; goal_match: False; ik_feasible: None; to_converged: None; to_valid: None; to_cost: None; violations: ['discrete goal: white_box final mode is (6, 1, 1), expected (6, 8, 1)']

Text feedback:
The plan has 1 mode(s); IK requires at least 2 modes (an initial mode and at least one transition). Extend the plan by appending at least one more mode that differs from the initial one.

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    from math import ceil, hypot

    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # The box starts 0.4 m ahead of the base. Secure both sides before lifting.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Budget travel around the short table using its footprint and 0.35 m
    # of clearance. The mirrored route has the same length.
    clearance = 0.35
    bypass_y = 0.70 + clearance
    route = [
        (-1.70, 0.0),
        (-1.05 - clearance, bypass_y),
        (-0.35 + clearance, bypass_y),
        (0.70, 0.0),
    ]
    step_count = 0
    for (x0, y0), (x1, y1) in zip(route, route[1:]):
        step_count += ceil(hypot(x1 - x0, y1 - y0) / 0.4) + 1

    walk(plan, step_count)

    # Transfer the load to the tall table before opening the grasp.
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

Performance metrics:
Combined score to maximize: 0.00
num_modes: 20; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: the first break lies between modes 2 and 19 of 20 (the break-point search was cut off by the time budget); modes 0–1 solve on their own.', 'modes 18–19: right_ee is pushed 1.25 m into white_box right (in all 2 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 1; kso_first_infeasible_mode: 19; kso_break_event: left_ee released, right_ee released

Text feedback:
Solver feedback:
KSO infeasible: the first break lies between modes 2 and 19 of 20 (the break-point search was cut off by the time budget); modes 0–1 solve on their own.
The 20-mode prefix failed 2 of 2 tries. Its violations:
- modes 18–19: right_ee is pushed 1.25 m into white_box right (in all 2 solves)
- modes 18–19: left_ee should touch white_box left but stays 0.78 m away from it (in all 2 solves)
- modes 18–19: right_sole should touch floor surface but stays 0.73 m away from it (in all 2 solves)
... and 18 smaller problems
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 18–19: left_sole should touch floor surface but stays 0.74 m away from it (in all 3 solves)
- modes 18–19: right_sole should touch floor surface but stays 0.73 m away from it (in all 3 solves)
- modes 17, 19: right_sole slides 0.60 m along floor surface although the contact is sticking (in all 3 solves)
... and 15 smaller problems
Repair probe skipped (evaluation time budget).

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Keep the verified initial grasp. Lift before walking toward the
    # near corner of the short table, where the box can be staged.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Walk empty-handed to the +Y side. A sliding palm contact lets the
    # solver move the robot along this specific side of the table.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 2)

    # Facing the box from +Y, the robot's left is toward +X. Acquire
    # that face while releasing the guide hand, then close the grasp.
    append_mode(plan, left_ee=(16, 1), right_ee=())
    append_mode(plan, right_ee=(18, 1))
    append_mode(plan, white_box=())

    # Allow room to clear the corner and turn toward the tall table.
    walk(plan, 7)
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

Performance metrics:
Combined score to maximize: 0.00
num_modes: 31; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: the first break lies between modes 2 and 15 of 31 (the break-point search was cut off by the time budget); modes 0–1 solve on their own.', 'mode 8: left upper arm penetrates torso by 0.09 m (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 1; kso_first_infeasible_mode: 15; kso_break_event: right_sole released

Text feedback:
Solver feedback:
KSO infeasible: the first break lies between modes 2 and 15 of 31 (the break-point search was cut off by the time budget); modes 0–1 solve on their own.
The 16-mode prefix failed 4 of 4 tries. Its violations:
- mode 8: left upper arm penetrates torso by 0.09 m (in all 4 solves)
- mode 8: left forearm penetrates torso by 0.07 m (in all 4 solves)
- mode 8: left_sole is tilted 1° against floor surface (cannot lie flat on it) (in all 4 solves)
... and 3 smaller problems
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 18–19, 29–30: left_ee is pushed 1.58 m into white_box front (in all 3 solves)
- modes 29–30: right_ee should touch white_box back but stays 1.15 m away from it (in all 3 solves)
- modes 29–30: right_sole should touch floor surface but stays 0.73 m away from it (in all 3 solves)
... and 20 smaller problems
Repair probe skipped (evaluation time budget).

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release = {"left_ee": (), "right_ee": ()}

    # Each phase applies its contact change before taking its walking steps.
    phases = [
        (grasp, 0),
        ({"white_box": ()}, 4),
        ({"white_box": (6, 2, 1)}, 0),
        (release, 0),

        # The box rests while the feet reposition along the +Y side.
        ({"right_ee": (3, 1)}, 2),
        ({"right_ee": (), "left_ee": (15, 1)}, 0),
        ({"right_ee": (17, 1)}, 0),

        # Carry from the side of the short table to the tall table.
        ({"white_box": ()}, 7),
        ({"white_box": (6, 8, 1)}, 0),
        (release, 0),
    ]

    for updates, steps in phases:
        append_mode(plan, **updates)
        if steps:
            walk(plan, steps)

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

Performance metrics:
Combined score to maximize: 0.00
num_modes: 27; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: the first break lies between modes 8 and 10 of 27 (the break-point search was cut off by the time budget); modes 0–7 solve on their own.', 'modes 2, 9: right_ee is tilted 2° against white_box right (cannot lie flat on it) (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 7; kso_first_infeasible_mode: 10; kso_break_event: right_ee -> table_short left

Text feedback:
Solver feedback:
KSO infeasible: the first break lies between modes 8 and 10 of 27 (the break-point search was cut off by the time budget); modes 0–7 solve on their own.
The 11-mode prefix failed 4 of 4 tries. Its violations:
- modes 2, 9: right_ee is tilted 2° against white_box right (cannot lie flat on it) (in all 4 solves)
- mode 2: torso penetrates white_box by 0.01 m (in all 4 solves)
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 9, 25–26: right_ee is pushed 1.48 m into white_box right (in all 3 solves)
- modes 25–26: left_ee should touch white_box left but stays 0.96 m away from it (in all 3 solves)
- modes 25–26: right_sole should touch floor surface but stays 0.44 m away from it (in all 3 solves)
... and 16 smaller problems
Repair probe skipped (evaluation time budget).


# Current program

Here is the current program we are trying to improve (you will need to propose a new program with the same inputs and outputs as the original program, but with improved internal implementation):

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Choose the staging stance while the floor still supports the box.
    walk(plan, 2)
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Follow the negative-y side, then round the corner to the positive-x face.
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 2))
    walk(plan, 3)
    append_mode(plan, left_ee=())
    walk(plan, 2)
    append_mode(plan, left_ee=(4, 1))
    append_mode(plan, left_ee=())

    # Regrasp from the aisle and carry the box to the final placement.
    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    walk(plan, 8)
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

Here are the performance metrics of the program:

Combined score to maximize: 0.00
num_modes: 37; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 15 of 37 (left_sole released, right_sole -> floor surface); modes 0–14 solve on their own.', 'mode 6: left_ee is pushed 0.33 m into white_box left (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 14; kso_first_infeasible_mode: 15; kso_break_event: left_sole released, right_sole -> floor surface

Here is additional text feedback about the current program:

Solver feedback:
KSO infeasible: first break at mode 15 of 37 (left_sole released, right_sole -> floor surface); modes 0–14 solve on their own.
The 16-mode prefix failed 4 of 4 tries. Its violations:
- mode 6: left_ee is pushed 0.33 m into white_box left (in all 4 solves)
- mode 6: left wrist penetrates white_box by 0.05 m (in 3 of 4 solves)
- mode 6: left forearm penetrates torso by 0.03 m (in 3 of 4 solves)
... and 5 smaller problems
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 34, 36: right_sole slides 0.93 m along floor surface although the contact is sticking (in all 3 solves)
- modes 22–23: left_ee is pushed 0.78 m into table_short front (in all 3 solves)
- modes 34, 36: left_sole slides 0.76 m along floor surface although the contact is sticking (in all 3 solves)
... and 22 smaller problems
Repair probe: inserting walk(plan, 2) before mode 4 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.


# Task

Rewrite the program to improve its performance on the specified metrics.
Provide the complete new program code.

IMPORTANT: Make sure your rewritten program maintains the same inputs and outputs as the original program, but with improved internal implementation.
