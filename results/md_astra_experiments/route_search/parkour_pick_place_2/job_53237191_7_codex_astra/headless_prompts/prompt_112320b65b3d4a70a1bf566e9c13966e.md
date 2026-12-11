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

# Allowed contact types for this experiment
Use sticking contact (type 1) for every active hand, foot, and object contact. For a free channel use (). Sliding contact (type 2) is outside the experiment. Check the last element of every nonempty contact tuple before returning the plan.

# Route guidance
The tall table is by the low table. Start by placing the box on the low table. Let go, brace on the low table and explicitly step both feet onto it one at a time. Adjust the stance on the low tabletop BEFORE regrasping the staged box, then carry it along the tabletop and place it on the tall table while both feet are still on the low table. Use sticking contacts for hands, feet and object. For a new plan vary a meaningful transfer, for example which hand braces the approach, the leading foot, the order of regrasp or where a supported release occurs. When a parent solves, preserve its load-bearing route and useful transitions. Unchanged expanded sequences or idle duplicate modes add nothing.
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
    """Stage the box on the low table, climb, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 2)
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=low_top)
    append_mode(plan, right_ee=(), left_sole=())
    append_mode(plan, left_sole=low_top)
    append_mode(plan, left_ee=())

    walk(plan, 3)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(not contact or contact[-1] == 1
               for seq in plan.values() for contact in seq)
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
num_modes: 34; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO failed on the full 34-mode plan (the evaluation time budget was spent before the prefix walk).', 'modes 28–31: right_ee is tilted 19° against white_box right (cannot lie flat on it) (in all 3 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: None; kso_first_infeasible_mode: None

Text feedback:
Solver feedback:
KSO failed on the full 34-mode plan (the evaluation time budget was spent before the prefix walk).
Violations of the full-plan solves (3):
- modes 28–31: right_ee is tilted 19° against white_box right (cannot lie flat on it) (in all 3 solves)
- modes 28–30: right_ee slides 0.22 m along white_box right although the contact is sticking (in all 3 solves)
- mode 29: right_ee hangs 0.19 m over the edge of white_box right (in all 3 solves)
- modes 29, 32–33: left_ee is tilted 10° against white_box left (cannot lie flat on it) (in all 3 solves)
... and 20 smaller problems
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Hint (slip): use a sliding contact (type 2) or re-grasp instead of keeping a sticking contact
Hint (overhang): the patch is too far toward the face's edge; approach so it sits fully on the face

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
    """Stage the box on the low table, climb up, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    append_mode(plan, left_ee=low_top, right_ee=low_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=low_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=low_top)
    append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 3)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(contact[-1] == 1 for seq in plan.values() for contact in seq if contact)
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
Combined score to maximize: 0.01
num_modes: 28; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: the first break lies between modes 2 and 27 of 28 (the break-point search was cut off by the time budget); modes 0–1 solve on their own.', 'modes 4, 22–23: right_ee is tilted 17° against white_box right (cannot lie flat on it) (in all 2 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 1; kso_first_infeasible_mode: 27; kso_break_event: left_ee released, right_ee released

Text feedback:
Solver feedback:
KSO infeasible: the first break lies between modes 2 and 27 of 28 (the break-point search was cut off by the time budget); modes 0–1 solve on their own.
The 28-mode prefix failed 2 of 2 tries. Its violations:
- modes 4, 22–23: right_ee is tilted 17° against white_box right (cannot lie flat on it) (in all 2 solves)
- modes 3–6, 22–23: left_ee is tilted 15° against white_box left (cannot lie flat on it) (in all 2 solves)
- modes 4, 23: right_ee is pushed 0.17 m into white_box right (in all 2 solves)
... and 30 smaller problems
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 11–12: right_sole has to drop 0.73 m from table_short top to floor surface and stops 0.23 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)
- modes 2, 8: right_ee is pushed 0.42 m into white_box right (in all 3 solves)
- modes 8, 10–11: left upper arm penetrates torso by 0.12 m (in all 3 solves)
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
    """Stage the box on the low table, climb, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # Pick up the box from the floor and stage it within reach from above.
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the rim with free hands, then brace for the first high step.
    walk(plan, 2)
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=low_top)
    append_mode(plan, left_ee=(), right_sole=())
    append_mode(plan, right_sole=low_top)
    append_mode(plan, right_ee=())

    # Set the stance before picking up the box for the second transfer.
    walk(plan, 3)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(not c or c[-1] == 1 for seq in plan.values() for c in seq)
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
Combined score to maximize: 0.08
num_modes: 33; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: the first break lies between modes 29 and 30 of 33 (the break-point search was cut off by the time budget); modes 0–28 solve on their own.', 'mode 5: left_ee is pushed 0.33 m into white_box left (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 28; kso_first_infeasible_mode: 30; kso_break_event: right_sole -> table_short top

Text feedback:
Solver feedback:
KSO infeasible: the first break lies between modes 29 and 30 of 33 (the break-point search was cut off by the time budget); modes 0–28 solve on their own.
The 31-mode prefix failed 4 of 4 tries. Its violations:
- mode 5: left_ee is pushed 0.33 m into white_box left (in all 4 solves)
- modes 27–28: left_ee slides 0.09 m along white_box left although the contact is sticking (in all 4 solves)
- modes 27–28: right_ee slides 0.08 m along white_box right although the contact is sticking (in all 4 solves)
... and 22 smaller problems
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Hint (slip): use a sliding contact (type 2) or re-grasp instead of keeping a sticking contact
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 17: right_sole has to drop 0.73 m from table_short top to floor surface and stops 0.28 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)
- modes 0, 8: left_sole slides 0.77 m along floor surface although the contact is sticking (in all 3 solves)
- modes 0, 7, 16–17: right_sole slides 0.76 m along floor surface although the contact is sticking (in all 3 solves)
... and 35 smaller problems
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
    """Stage the box on the low table, climb up, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # Choose floor footholds that serve both pickup and staging.
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Approach the edge with the box already supported.
    walk(plan, 2)
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=low_top, right_sole=())
    append_mode(plan, right_sole=low_top, left_ee=())
    append_mode(plan, right_ee=())

    walk(plan, 3)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 2)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(contact[-1] == 1 for seq in plan.values() for contact in seq if contact)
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
Combined score to maximize: 1.01
num_modes: 28; goal_match: True; ik_feasible: True; to_converged: True; to_valid: True; to_cost: 24.29; violations: ['mode 5: forces on white_box do not balance (0.0233 N·m): its contacts cannot hold or support it']; kso_goal_mode: soft (hard target missed); to_max_violation: 0.04; to_jerk_per_mode: 1878.49

Text feedback:
Solver feedback:
TO converged; largest remaining violations (reducing them raises the score):
- mode 5: forces on white_box do not balance (0.0233 N·m): its contacts cannot hold or support it
- mode 5: the robot motion is inconsistent with its dynamics (residual 0.0128)
Hint (object_balance): the object needs contacts that can carry its weight (opposite faces or from below)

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
    """Stage the box on the low table, climb, and transfer it to the tall table."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    walk(plan, 2)
    append_mode(plan, left_ee=low_top, right_ee=low_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=low_top)
    append_mode(plan, right_ee=(), left_sole=())
    append_mode(plan, left_sole=low_top)
    append_mode(plan, left_ee=())

    walk(plan, 3)
    append_mode(plan, right_ee=box_right)
    append_mode(plan, left_ee=box_left)
    append_mode(plan, white_box=())
    walk(plan, 2)

    # Rest the load before changing the stance and grasp for the final reach.
    append_mode(plan, white_box=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(not contact or contact[-1] == 1
               for seq in plan.values() for contact in seq)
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
Combined score to maximize: 1.01
num_modes: 37; goal_match: True; ik_feasible: True; to_converged: True; to_valid: True; to_cost: 19.36; violations: ['mode 34: forces on white_box do not balance (0.0321 N·m): its contacts cannot hold or support it']; kso_goal_mode: hard; to_max_violation: 0.05; to_jerk_per_mode: 1615.79

Text feedback:
Solver feedback:
TO converged; largest remaining violations (reducing them raises the score):
- mode 34: forces on white_box do not balance (0.0321 N·m): its contacts cannot hold or support it
Hint (object_balance): the object needs contacts that can carry its weight (opposite faces or from below)


# Current program

Here is the current program we are trying to improve (you will need to propose a modification to it below):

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
    low_top = (2, 1)
    box_left = (15, 1)
    box_right = (17, 1)

    # Choose a floor stance that serves both the pickup and the first placement.
    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    append_mode(plan, white_box=(6, 2, 1))

    # Transfer the hands one at a time while the box rests on the low table.
    append_mode(plan, right_ee=())
    append_mode(plan, right_ee=low_top, left_ee=())
    append_mode(plan, left_ee=low_top)

    # Brace with both hands for the high first step. Keep the right brace
    # until the trailing foot has joined the left foot on the tabletop.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=low_top)
    append_mode(plan, left_ee=(), right_sole=())
    append_mode(plan, right_sole=low_top)
    append_mode(plan, right_ee=())

    walk(plan, 2)
    append_mode(plan, left_ee=box_left, right_ee=box_right)
    append_mode(plan, white_box=())
    walk(plan, 3)
    append_mode(plan, white_box=(6, 8, 1))
    append_mode(plan, left_ee=(), right_ee=())

    assert all(not c or c[-1] == 1 for seq in plan.values() for c in seq)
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
num_modes: 26; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 24 of 26 (white_box set down on table_tall top); modes 0–23 solve on their own.', "mode 12: right_sole has to drop 0.73 m from table_short top to floor surface and stops 0.01 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)"]; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 23; kso_first_infeasible_mode: 24; kso_break_event: white_box set down on table_tall top

Here is additional text feedback about the current program:

Solver feedback:
KSO infeasible: first break at mode 24 of 26 (white_box set down on table_tall top); modes 0–23 solve on their own.
The 25-mode prefix failed 4 of 4 tries. Its violations:
- mode 12: right_sole has to drop 0.73 m from table_short top to floor surface and stops 0.01 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)
- modes 9, 11–12: right_ee moves 0.09 m off table_short top while it should stay in contact (in all 4 solves)
- modes 10, 12, 14: right_ee is tilted 5° against table_short top (cannot lie flat on it) (in all 4 solves)
... and 12 smaller problems
(15 other problems appeared in only one solve each: solver noise, not necessarily a flaw of the plan)
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 11: right_sole has to drop 0.73 m from table_short top to floor surface and stops 0.03 m short. A drop that large is near the legs' limit; give the robot at least two walking steps on table_short top before the step down so it can reach the edge (climbing down backwards, facing table_short top, also works)
- mode 18: left_ee is pushed 0.33 m into white_box left (in all 3 solves)
- modes 0, 10–11: right_sole slides 0.21 m along floor surface although the contact is sticking (in all 3 solves)
... and 17 smaller problems
Repair probe: inserting walk(plan, 2) before mode 24 (white_box set down on table_tall top), before mode 4 (left_ee -> white_box left, right_ee -> white_box right) did not make the plan feasible; the fix is elsewhere.


# Instructions

Make sure that the changes you propose are consistent with each other. For example, if you refer to a new config variable somewhere, you should also propose a change to add that variable.

Note that the changes you propose will be applied sequentially, so you should assume that the previous changes have already been applied when writing the SEARCH block.

# Task

Suggest a new idea to improve the performance of the code that is inspired by your expert knowledge of the considered subject.
Your goal is to maximize the `combined_score` of the program.
Describe each change with a SEARCH/REPLACE block.

IMPORTANT: Do not rewrite the entire program - focus on targeted improvements.
