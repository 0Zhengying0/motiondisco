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
- The benchmark evaluates a whole plan. A feasible prefix can end at a
  pose from which the next contact is out of reach. If needed, revise the
  approach before the first reported break. A timeout leaves the break unknown.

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

# Parent selection
Fully KSO-feasible plans with converged TO rank highest. KSO-feasible plans
without converged TO rank below them. Within each of these groups a lower TO
cost is preferred. A failed KSO can earn credit for contact events reached
before the break. Repeated walking steps alone need not add contact events.

Before editing the contact sequence, trace the support surface under each
foot and the support or grasp that carries each object at each change of
height. When a foot constrained to the floor ends up near the height of a
table, explicitly consider a step onto that table, a temporary placement,
and which edge faces the destination. walk() cannot change support surfaces
or encode travel direction. Check both the approach to first contact and
whether the grasp leaves room to reach the original final position.

You MUST respond using an edit name, description, and the exact SEARCH/REPLACE diff format shown below to indicate changes:

<NAME>
A shortened name summarizing the edit you are proposing. Lowercase, no spaces, underscores allowed.
</NAME>

<DESCRIPTION>
A description and argumentation process of the edit you are proposing.
</DESCRIPTION>

<DIFF>
<<<<<<< SEARCH
# Original code to find and replace (must match exactly including indentation)
=======
# New replacement code
>>>>>>> REPLACE

</DIFF>


Example of a valid diff format:
<DIFF>
<<<<<<< SEARCH
for i in range(m):
    for j in range(p):
        for k in range(n):
            C[i, j] += A[i, k] * B[k, j]
=======
# Reorder loops for better memory access pattern
for i in range(m):
    for k in range(n):
        for j in range(p):
            C[i, j] += A[i, k] * B[k, j]
>>>>>>> REPLACE

</DIFF>

* You may only modify text that lies below a line containing "EVOLVE-BLOCK-START" and above the next "EVOLVE-BLOCK-END". Everything outside those markers is read-only.
* Do not repeat the markers "EVOLVE-BLOCK-START" and "EVOLVE-BLOCK-END" in the SEARCH/REPLACE blocks.  
* Every block’s SEARCH section must be copied **verbatim** from the current file, including indentation.
* You can propose multiple independent edits. SEARCH/REPLACE blocks follow one after another. DO NOT ADD ANY OTHER TEXT BETWEEN THESE BLOCKS.
* Make sure the file still runs after your changes.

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
    """Stage the box, climb onto the short table, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # The box starts 0.30 m ahead of the base. Secure it before lifting.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Move beside the staged box and brace both palms for the high step.
    walk(plan, 3)
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Find a stance for the side grasp while the box still rests on the table.
    walk(plan, 3)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())

    # Both soles now step on the short tabletop during the final carry.
    walk(plan, 3)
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
Combined score to maximize: 0.04
num_modes: 31; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 15 of 31 (right_sole -> table_short top); modes 0–14 solve on their own.', "mode 15: left_sole has to drop 0.73 m from table_short top to floor surface and stops 0.02 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)"]; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 14; kso_first_infeasible_mode: 15; kso_break_event: right_sole -> table_short top

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 15 of 31 (right_sole -> table_short top); modes 0–14 solve on their own.
The 16-mode prefix failed 4 of 4 tries. Its violations:
- mode 15: left_sole has to drop 0.73 m from table_short top to floor surface and stops 0.02 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)
- mode 15: left thigh penetrates table_short by 0.03 m (in all 4 solves)
- modes 13–14: left_ee is tilted 1° against table_short top (cannot lie flat on it) (in all 4 solves)
... and 4 smaller problems
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 25: right_ee is pushed 0.38 m into white_box right (in all 3 solves)
- modes 5–6: left_ee is pushed 0.34 m into white_box left (in all 3 solves)
- modes 1, 6, 23, 25, 27, 29–30: right_ee is tilted 10° against white_box right (cannot lie flat on it) (in all 3 solves)
... and 29 smaller problems
Repair probe: walk(plan, 2) inserted right before mode 1 (left_ee -> white_box left, right_ee -> white_box right) made the whole plan KSO-feasible in one solve; try that edit.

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
    """Guide the box across the short table and push it into place on the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # The initial box is within reach from the floor on its negative-x side.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))

    # Keep both hands on the box as the feet round the short table on the floor.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 6)

    # Lift from the positive-x end and carry the box alongside the tall table.
    append_mode(plan, white_box=())
    walk(plan, 4)
    append_mode(plan, white_box=(6, 8, 1))

    # The tall table supports the load while the right hand pushes inward.
    append_mode(plan, left_ee=(), white_box=(6, 8, 2))
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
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
Combined score to maximize: 0.04
num_modes: 26; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 13 of 26 (left_sole -> floor surface, right_sole released); modes 0–12 solve on their own.', 'modes 1–13: right_ee is tilted 67° against white_box right (cannot lie flat on it) (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 12; kso_first_infeasible_mode: 13; kso_break_event: left_sole -> floor surface, right_sole released

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 13 of 26 (left_sole -> floor surface, right_sole released); modes 0–12 solve on their own.
The 14-mode prefix failed 4 of 4 tries. Its violations:
- modes 1–13: right_ee is tilted 67° against white_box right (cannot lie flat on it) (in all 4 solves)
- modes 1–12: right_ee moves 0.69 m off white_box right while it should stay in contact (in all 4 solves)
- modes 1–13: left_ee is tilted 29° against white_box left (cannot lie flat on it) (in all 4 solves)
... and 29 smaller problems
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 24–25: right_ee should touch white_box right but stays 0.64 m away from it (in all 3 solves)
- modes 22–23: right_sole should touch floor surface but stays 0.14 m away from it (in all 3 solves)
- modes 22–23: left_sole should touch floor surface but stays 0.10 m away from it (in all 3 solves)
... and 13 smaller problems
Repair probe: inserting walk(plan, 2) before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.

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
    """Stage the box, climb onto the short table, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Adjust the floor stance while the box rests, then grasp its sides.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the near edge with both hands free, then brace for the climb.
    walk(plan, 3)
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Adjust the stance around the staged box before taking its weight.
    walk(plan, 3)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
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
Combined score to maximize: 0.05
num_modes: 34; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 21 of 34 (left_ee released, right_ee released); modes 0–20 solve on their own.', 'modes 10–11: left_ee is tilted 11° against white_box left (cannot lie flat on it) (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 20; kso_first_infeasible_mode: 21; kso_break_event: left_ee released, right_ee released

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 21 of 34 (left_ee released, right_ee released); modes 0–20 solve on their own.
The 22-mode prefix failed 4 of 4 tries. Its violations:
- modes 10–11: left_ee is tilted 11° against white_box left (cannot lie flat on it) (in all 4 solves)
- modes 5, 10–11: right_ee is tilted 10° against white_box right (cannot lie flat on it) (in all 4 solves)
- mode 10: right_ee should touch white_box right but stays 0.05 m away from it (in all 4 solves)
... and 31 smaller problems
(1 other problems appeared in only one solve each: solver noise, not necessarily a flaw of the plan)
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 5, 10: right_ee is pushed 0.33 m into white_box right (in all 3 solves)
- modes 32–33: right thigh penetrates white_box by 0.09 m (in all 3 solves)
- mode 16: waist penetrates table_short by 0.08 m (in all 3 solves)
... and 3 smaller problems
Repair probe: inserting walk(plan, 2) before mode 21 (left_ee released, right_ee released), before mode 4 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.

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

    # Pick from the floor and bring the box to the short tabletop.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))

    # Round the corner while the box rests. The right palm stays on
    # the negative-y face, which is accessible from the aisle.
    append_mode(plan, left_ee=())
    walk(plan, 4)
    append_mode(plan, left_ee=(5, 2))

    # Guide the supported box along the short table. Both soles step
    # on the floor while the left palm can slide along the table side.
    append_mode(plan, white_box=(6, 2, 2))
    walk(plan, 4)
    append_mode(plan, white_box=(6, 2, 1), left_ee=())

    # Restore the opposing grasp before lifting across the height change.
    append_mode(plan, left_ee=box_left)
    append_mode(plan, white_box=())
    walk(plan, 5)
    append_mode(plan, white_box=(6, 8, 2))

    # The right palm can push inward from the aisle once the box lands.
    append_mode(plan, left_ee=())
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, right_ee=())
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
Combined score to maximize: 0.06
num_modes: 34; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 25 of 34 (left_sole released, right_sole -> floor surface); modes 0–24 solve on their own.', 'mode 9: right upper arm penetrates torso by 0.09 m (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 24; kso_first_infeasible_mode: 25; kso_break_event: left_sole released, right_sole -> floor surface

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 25 of 34 (left_sole released, right_sole -> floor surface); modes 0–24 solve on their own.
The 26-mode prefix failed 4 of 4 tries. Its violations:
- mode 9: right upper arm penetrates torso by 0.09 m (in all 4 solves)
- modes 9, 24: right_ee is tilted 5° against white_box right (cannot lie flat on it) (in all 4 solves)
- mode 9: right forearm penetrates torso by 0.07 m (in all 4 solves)
... and 9 smaller problems
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 8, 28: left_ee is pushed 0.34 m into white_box left (in all 3 solves)
- modes 23, 30–31: right_ee is pushed 0.34 m into white_box right (in all 3 solves)
- modes 18, 32–33: right_ee should touch white_box right but stays 0.25 m away from it (in all 3 solves)
... and 26 smaller problems
Repair probe: inserting walk(plan, 2) before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.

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
    """Stage the box, climb onto the short table, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # The box starts 0.30 m ahead of the base. Secure it before lifting.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the near edge with both hands free, then brace for the climb.
    walk(plan, 2)
    append_mode(plan, left_ee=(2, 1), right_ee=(2, 1))
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(2, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Adjust the stance around the staged box before taking its weight.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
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
Combined score to maximize: 0.07
num_modes: 29; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 22 of 29 (white_box lifted); modes 0–21 solve on their own.', 'mode 2: right upper arm penetrates torso by 0.12 m (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 21; kso_first_infeasible_mode: 22; kso_break_event: white_box lifted

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 22 of 29 (white_box lifted); modes 0–21 solve on their own.
The 23-mode prefix failed 4 of 4 tries. Its violations:
- mode 2: right upper arm penetrates torso by 0.12 m (in all 4 solves)
- mode 2: right forearm penetrates torso by 0.09 m (in all 4 solves)
- mode 2: left_ee is tilted 5° against white_box left (cannot lie flat on it) (in all 4 solves)
... and 6 smaller problems
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 1–2: white_box ends up on top of left upper arm instead of resting with its bottom face on floor surface (0.27 m too high, 0.02 m into left upper arm). There is no room for it there; move clear of left upper arm before putting it down
- modes 1–2: white_box ends up on top of right upper arm instead of resting with its bottom face on floor surface (0.07 m too high, 0.06 m into right upper arm). There is no room for it there; move clear of right upper arm before putting it down
- mode 28: left_ee is pushed 0.33 m into white_box left (in all 3 solves)
... and 9 smaller problems
Repair probe: inserting walk(plan, 2) before mode 22 (white_box lifted), before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.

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
    """Stage the box on the short table and complete the transfer from the aisle."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # The box starts 0.30 m ahead of the base. Secure it before lifting.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Round the positive-Y corner while the short table carries the box.
    walk(plan, 4)
    append_mode(plan, right_ee=(3, 1))
    append_mode(plan, right_ee=())
    walk(plan, 3)

    # Facing inward from positive Y, the robot's left is toward positive X.
    append_mode(plan, left_ee=(16, 1), right_ee=(18, 1))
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
Combined score to maximize: 0.07
num_modes: 30; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 22 of 30 (right_sole released); modes 0–21 solve on their own.', 'mode 20: left_ee is pushed 0.34 m into white_box front (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 21; kso_first_infeasible_mode: 22; kso_break_event: right_sole released

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 22 of 30 (right_sole released); modes 0–21 solve on their own.
The 23-mode prefix failed 4 of 4 tries. Its violations:
- mode 20: left_ee is pushed 0.34 m into white_box front (in all 4 solves)
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 4: left_ee is tilted 40° against white_box left (cannot lie flat on it) (in all 3 solves)
- modes 20–21, 25, 28–29: left_ee is pushed 0.59 m into white_box front (in all 3 solves)
- modes 21, 23, 25, 28: left_ee is tilted 22° against white_box front (cannot lie flat on it) (in all 3 solves)
... and 23 smaller problems
Repair probe: inserting walk(plan, 2) before mode 22 (right_sole released), before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.


# Current program

Here is the current program we are trying to improve (you will need to propose a modification to it below):

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Stage the box, climb the short table, and carry the box to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    short_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # Keep both hands on the box until its bottom rests on the short table.
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Adjust the floor stance, then brace both palms for the high first step.
    walk(plan, 2)
    append_mode(plan, left_ee=short_top, right_ee=short_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=short_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=short_top)
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition on the tabletop before taking the load again.
    walk(plan, 3)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())

    # Both feet can reposition on the short table during the final approach.
    walk(plan, 3)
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

Combined score to maximize: 0.08
num_modes: 30; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 28 of 30 (white_box set down on table_tall top); modes 0–27 solve on their own.', 'mode 1: right_ee is pushed 0.34 m into white_box right (in 3 of 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 27; kso_first_infeasible_mode: 28; kso_break_event: white_box set down on table_tall top

Here is additional text feedback about the current program:

Solver feedback:
KSO infeasible: first break at mode 28 of 30 (white_box set down on table_tall top); modes 0–27 solve on their own.
The 29-mode prefix failed 4 of 4 tries. Its violations:
- mode 1: right_ee is pushed 0.34 m into white_box right (in 3 of 4 solves)
- mode 4: left_ee is pushed 0.33 m into white_box left (in 3 of 4 solves)
- modes 3–4: left_ee slides 0.06 m along white_box left although the contact is sticking (in 3 of 4 solves)
... and 12 smaller problems
(3 other problems appeared in only one solve each: solver noise, not necessarily a flaw of the plan)
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Hint (slip): use a sliding contact (type 2) or re-grasp instead of keeping a sticking contact
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 28: white_box ends up on top of torso instead of resting with its bottom face on table_tall top (0.14 m too high, 0.02 m into torso). There is no room for it there; move clear of torso before putting it down
- modes 14–15: right_sole has to drop 0.73 m from table_short top to floor surface and stops 0.28 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)
- modes 3, 29: right_ee is pushed 0.34 m into white_box right (in all 3 solves)
... and 31 smaller problems
Repair probe: inserting walk(plan, 2) before mode 28 (white_box set down on table_tall top), before mode 1 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.


# Instructions

Make sure that the changes you propose are consistent with each other. For example, if you refer to a new config variable somewhere, you should also propose a change to add that variable.

Note that the changes you propose will be applied sequentially, so you should assume that the previous changes have already been applied when writing the SEARCH block.

# Task

Suggest a new idea to improve the performance of the code that is inspired by your expert knowledge of the considered subject.
Your goal is to maximize the `combined_score` of the program.
Describe each change with a SEARCH/REPLACE block.

IMPORTANT: Do not rewrite the entire program - focus on targeted improvements.
