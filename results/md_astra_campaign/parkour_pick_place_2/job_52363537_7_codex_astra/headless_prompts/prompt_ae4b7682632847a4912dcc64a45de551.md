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

# ---- Active task: motiondisco.parkour_pick_place_2/default/place_box_on_table ----

Pick the white box and place it on the elevated table.

# Discrete contact goal
The FINAL mode of your contact_mode_seq must satisfy:
  "white_box": final entry must be (6, 8, 1)  (self_id=6, env_id=8, contact_type=1)

Only plans whose final mode matches every entry above are passed to the IK and TO solvers; any other plan scores 0.

# Goal targets
(goal: box_on_table)

  - object 'white_box' final xyz near (0.700, 0.000, 1.265)

  IK solver: the targets must be reached within the tolerance; if no solve with the hard target succeeds, a solve that only pulls toward it is tried, the miss distance is reported and the plan ranks below one that reaches the target.
  TO solver: the targets are not used.

# ---- Scene geometry ----

The scene's initial geometry (meters; xyz is the body centre, half-extents are half the side lengths):
  robot base: xyz=[-1.00, 0.00, 0.77]
  floor (fixed): xyz=[0.00, 0.00, 0.00] (plane)
  table_short (fixed): xyz=[0.00, 0.00, 0.36] half-extents=[0.35, 0.7, 0.365] (x -0.35..0.35, y -0.70..0.70, top z 0.73)
  table_tall (fixed): xyz=[0.80, 0.00, 0.56] half-extents=[0.395, 0.395, 0.565] (x 0.41..1.20, y -0.40..0.40, top z 1.13)
  white_box (movable): xyz=[-0.70, 0.00, 0.14] half-extents=[0.133, 0.128, 0.135] (footprint 0.27 x 0.26, height 0.27)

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

Design a completely different algorithm approach to solve the same problem.
Ignore the current implementation and think of alternative algorithmic strategies that could achieve better performance.
You MUST respond using a short summary name, description and the full code:

<NAME>
A shortened name summarizing the code you are proposing. Lowercase, no spaces, underscores allowed.
</NAME>

<DESCRIPTION>
Explain the completely different algorithmic approach you are taking and why it should perform better than the current implementation.
</DESCRIPTION>

<CODE>
```{language}
# The completely new algorithm implementation here.
```
</CODE>

* Keep the markers "EVOLVE-BLOCK-START" and "EVOLVE-BLOCK-END" in the code.
* Your algorithm should solve the same problem but use a fundamentally different approach.
* Ensure the same inputs and outputs are maintained.
* Think outside the box - consider different data structures, algorithms, or paradigms.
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
    """Stage the box on the short table and approach the tall table from the side."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Lift from the floor with opposing palms and approach the short table.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Use the positive-y side face as a waypoint while the box is supported.
    walk(plan, 6)
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())

    # Regrasp before lifting, then set the box down before releasing it.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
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

Performance metrics:
Combined score to maximize: 0.00
num_modes: 28; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: the first break lies between modes 15 and 20 of 28 (the break-point search was cut off by the time budget); modes 0–14 solve on their own.', 'mode 18: right_ee is pushed 0.33 m into white_box right (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 14; kso_first_infeasible_mode: 20; kso_break_event: right_sole released

Text feedback:
Solver feedback:
KSO infeasible: the first break lies between modes 15 and 20 of 28 (the break-point search was cut off by the time budget); modes 0–14 solve on their own.
The 21-mode prefix failed 4 of 4 tries. Its violations:
- mode 18: right_ee is pushed 0.33 m into white_box right (in all 4 solves)
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 7–8: left_ee is pushed 0.34 m into white_box left (in all 3 solves)
- modes 26–27: left_sole should touch floor surface but stays 0.19 m away from it (in all 3 solves)
- modes 26–27: right_sole should touch floor surface but stays 0.12 m away from it (in all 3 solves)
... and 10 smaller problems
Repair probe skipped (evaluation time budget).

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
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Stage the box on the short table so it stays supported during the turn.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the positive-y edge, then step alongside it.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 2)
    append_mode(plan, right_ee=())

    # Carry the box from the side of the short table to the tall tabletop.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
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

Performance metrics:
Combined score to maximize: 0.00
num_modes: 29; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 14 of 29 (right_ee -> table_short left (sliding)); modes 0–13 solve on their own.', 'modes 7–8: right_ee is pushed 0.20 m into white_box right (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 13; kso_first_infeasible_mode: 14; kso_break_event: right_ee -> table_short left (sliding)

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 14 of 29 (right_ee -> table_short left (sliding)); modes 0–13 solve on their own.
The 15-mode prefix failed 4 of 4 tries. Its violations:
- modes 7–8: right_ee is pushed 0.20 m into white_box right (in all 4 solves)
- modes 7–8: right wrist penetrates white_box by 0.05 m (in all 4 solves)
- modes 7–8: left upper arm penetrates torso by 0.03 m (in all 4 solves)
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 7, 27–28: right_ee is pushed 0.72 m into white_box right (in all 3 solves)
- modes 27–28: right_sole should touch floor surface but stays 0.17 m away from it (in all 3 solves)
- mode 27: left_ee should touch white_box left but stays 0.14 m away from it (in all 3 solves)
... and 16 smaller problems
Repair probe: inserting walk(plan, 2) before mode 14 (right_ee -> table_short left (sliding)), before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)

    # Preserve the solved pickup and carry through mode 13.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 10)

    # Park the box while the robot rounds the short table's corner.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 2))
    walk(plan, 3)
    append_mode(plan, right_ee=())

    # Retrieve the box from the accessible side and carry it to the tall table.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 1))

    # From positive y, the left hand can push inward on the box's near face.
    append_mode(plan, right_ee=(), white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=())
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
num_modes: 39; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 35 of 39 (white_box set down on table_tall top); modes 0–34 solve on their own.', 'mode 35: right_sole should touch floor surface but stays 0.19 m away from it (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 34; kso_first_infeasible_mode: 35; kso_break_event: white_box set down on table_tall top

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 35 of 39 (white_box set down on table_tall top); modes 0–34 solve on their own.
The 36-mode prefix failed 4 of 4 tries. Its violations:
- mode 35: right_sole should touch floor surface but stays 0.19 m away from it (in all 4 solves)
- mode 35: left_sole should touch floor surface but stays 0.14 m away from it (in all 4 solves)
- mode 35: left thigh penetrates table_short by 0.08 m (in all 4 solves)
... and 2 smaller problems
(19 other problems appeared in only one solve each: solver noise, not necessarily a flaw of the plan)
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 35–36: left_sole should touch floor surface but stays 0.19 m away from it (in all 3 solves)
- modes 35–36: right thigh penetrates table_short by 0.11 m (in all 3 solves)
- modes 37–38: left_ee should touch white_box left but stays 0.10 m away from it (in all 3 solves)
... and 11 smaller problems
Repair probe: inserting walk(plan, 2) before mode 35 (white_box set down on table_tall top), before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    box_left = (15, 1)
    box_right = (17, 1)
    short_table_right = (5, 1)
    on_short_table = (6, 2, 1)
    on_tall_table = (6, 8, 1)
    sliding_on_tall_table = (6, 8, 2)

    def stage_box():
        append_mode(plan, left_ee=box_left, right_ee=box_right)
        append_mode(plan, white_box=())
        walk(plan, 2)
        append_mode(plan, white_box=on_short_table)
        append_mode(plan, left_ee=(), right_ee=())

    def regrip_from_side():
        walk(plan, 4)
        append_mode(plan, left_ee=short_table_right)
        append_mode(plan, left_ee=(), right_ee=box_right)
        append_mode(plan, left_ee=box_left)

    def carry_and_place():
        append_mode(plan, white_box=())
        walk(plan, 8)
        append_mode(plan, white_box=on_tall_table)

        # The table bears the weight while the negative-y hand pushes inward.
        append_mode(plan, left_ee=(), white_box=sliding_on_tall_table)
        walk(plan, 2)
        append_mode(plan, white_box=on_tall_table)
        append_mode(plan, right_ee=())

    stage_box()
    regrip_from_side()
    carry_and_place()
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
num_modes: 33; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 16 of 33 (white_box lifted); modes 0–15 solve on their own.', 'mode 5: torso penetrates white_box by 0.03 m (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 15; kso_first_infeasible_mode: 16; kso_break_event: white_box lifted

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 16 of 33 (white_box lifted); modes 0–15 solve on their own.
The 17-mode prefix failed 4 of 4 tries. Its violations:
- mode 5: torso penetrates white_box by 0.03 m (in all 4 solves)
- mode 5: right_ee is tilted 1° against white_box right (cannot lie flat on it) (in all 4 solves)
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 26–32: right_ee should touch white_box right but stays 0.39 m away from it (in all 3 solves)
- modes 25, 28, 31: right upper arm penetrates torso by 0.13 m (in all 3 solves)
- modes 26–28, 30: right_sole should touch floor surface but stays 0.12 m away from it (in all 3 solves)
... and 20 smaller problems
Repair probe: inserting walk(plan, 2) before mode 16 (white_box lifted), before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.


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

    box_left = (15, 1)
    box_right = (17, 1)
    short_table_side = (3, 1)
    on_short_table = (6, 2, 1)
    on_tall_table = (6, 8, 1)

    # Lift from the floor and stage the box on the near part of the short table.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=on_short_table)
    append_mode(plan, left_ee=(), right_ee=())

    # Walk around the short table. Touching its side selects the positive-y route.
    walk(plan, 6)
    append_mode(plan, right_ee=short_table_side)
    append_mode(plan, right_ee=())
    walk(plan, 2)

    # Regrip before lifting, then keep both hands on the box through touchdown.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=on_tall_table)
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
num_modes: 31; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 22 of 31 (white_box lifted); modes 0–21 solve on their own.', 'mode 8: right_ee is pushed 0.33 m into white_box right (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 21; kso_first_infeasible_mode: 22; kso_break_event: white_box lifted

Here is additional text feedback about the current program:

Solver feedback:
KSO infeasible: first break at mode 22 of 31 (white_box lifted); modes 0–21 solve on their own.
The 23-mode prefix failed 4 of 4 tries. Its violations:
- mode 8: right_ee is pushed 0.33 m into white_box right (in all 4 solves)
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 29–30: left_sole should touch floor surface but stays 0.22 m away from it (in all 3 solves)
- modes 29–30: right_sole should touch floor surface but stays 0.12 m away from it (in all 3 solves)
- modes 29–30: right thigh penetrates table_short by 0.10 m (in all 3 solves)
... and 11 smaller problems
Repair probe: inserting walk(plan, 2) before mode 22 (white_box lifted), before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.


# Task

Rewrite the program to improve its performance on the specified metrics.
Provide the complete new program code.

IMPORTANT: Make sure your rewritten program maintains the same inputs and outputs as the original program, but with improved internal implementation.
