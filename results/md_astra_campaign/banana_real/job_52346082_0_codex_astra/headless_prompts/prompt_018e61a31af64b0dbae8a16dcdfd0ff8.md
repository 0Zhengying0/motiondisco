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

# ---- Active task: motiondisco.banana_real/default/grasp_banana ----

Reach and grasp the banana.

# Discrete contact goal
The FINAL mode of your contact_mode_seq must satisfy:
  "left_ee": final entry must be (9, 1)  (env_id=9, contact_type=1)
  "right_ee": final entry must be (11, 1)  (env_id=11, contact_type=1)

Only plans whose final mode matches every entry above are passed to the IK and TO solvers; any other plan scores 0.

# Goal targets
(goal: robot_base_while_grasping)

  - robot base final xyz near (0.988, 0.000, 1.820)

  IK solver: the targets must be reached within the tolerance; if no solve with the hard target succeeds, a solve that only pulls toward it is tried, the miss distance is reported and the plan ranks below one that reaches the target.
  TO solver: the targets are not used.

# ---- Scene geometry ----

The scene's initial geometry (meters; xyz is the body centre, half-extents are half the side lengths):
  robot base: xyz=[0.00, 0.00, 0.77]
  floor (fixed): xyz=[0.00, 0.00, 0.00] (plane)
  table_short (fixed): xyz=[1.00, 0.00, 0.36] half-extents=[0.35, 0.7, 0.365] (x 0.65..1.35, y -0.70..0.70, top z 0.73)
  banana (fixed): xyz=[1.00, 0.00, 2.50] half-extents=[0.03, 0.03, 0.075] (x 0.97..1.03, y -0.03..0.03, top z 2.58)
  crate (movable): xyz=[0.40, 0.00, 0.15] half-extents=[0.15, 0.2, 0.15] (footprint 0.30 x 0.40, height 0.30)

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
  banana:
    env_id 8   = banana_feat1  (self_id 1)  [top]
    env_id 9   = banana_feat2  (self_id 2)  [left]
    env_id 10  = banana_feat3  (self_id 3)  [front]
    env_id 11  = banana_feat4  (self_id 4)  [right]
    env_id 12  = banana_feat5  (self_id 5)  [back]
    env_id 13  = banana_feat6  (self_id 6)  [bottom]
  crate:
    env_id 14  = crate_feat1  (self_id 1)  [top]
    env_id 15  = crate_feat2  (self_id 2)  [left]
    env_id 16  = crate_feat3  (self_id 3)  [front]
    env_id 17  = crate_feat4  (self_id 4)  [right]
    env_id 18  = crate_feat5  (self_id 5)  [back]
    env_id 19  = crate_feat6  (self_id 6)  [bottom]

Face names are directions in the object's own frame: top / bottom = +Z / -Z,
front / back = +X / -X, left / right = +Y / -Y. Planes have a single
`surface` face.

Required channels: "left_ee", "right_ee", "left_sole", "right_sole", "crate"

The scene's initial mode (use this as mode 0):

    contact_mode_seq = {
        'left_sole' : [(1, 1)],
        'right_sole': [(1, 1)],
        'left_ee'   : [()],
        'right_ee'  : [()],
        'crate'     : [(6, 1, 1)],
    }

Movable objects (each needs its own channel): "crate"

# ---- Scoring ----

A plan scores 0 unless its final mode matches the discrete contact goal, the IK solver finds the whole plan
feasible and trajectory optimization (TO) then produces a cost.
Feasible plans are ranked by that TO cost: lower constraint violation
and smoother control rank higher. Plans identical to one already
evaluated in this run, and plans over the mode cap, also score 0.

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
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table_top = (2, 1)
    crate_top = (14, 1)

    # Lift before advancing so the crate clears the near edge of the table.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=free)
    walk(plan, 4)
    append_mode(plan, crate=(6, 2, 1))

    # Transfer each palm to the table while the crate rests on its base.
    append_mode(plan, left_ee=free)
    append_mode(plan, left_ee=table_top, right_ee=free)
    append_mode(plan, right_ee=table_top)

    # Keep both palms planted as support transfers from floor to tabletop.
    append_mode(plan, right_sole=free)
    append_mode(plan, right_sole=table_top, left_sole=free)
    append_mode(plan, left_sole=table_top)
    append_mode(plan, left_ee=free, right_ee=free)

    # Reposition on the tabletop before stepping onto the smaller support.
    walk(plan, 2)
    append_mode(plan, right_sole=free)
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_sole=free)
    append_mode(plan, left_sole=crate_top)

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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
num_modes: 24; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 12 of 24 (right_sole released); modes 0–11 solve on their own.', 'mode 7: left_ee is pushed 0.25 m into crate left (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 11; kso_first_infeasible_mode: 12; kso_break_event: right_sole released

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 12 of 24 (right_sole released); modes 0–11 solve on their own.
The 13-mode prefix failed 4 of 4 tries. Its violations:
- mode 7: left_ee is pushed 0.25 m into crate left (in all 4 solves)
- modes 6–7: left_ee moves 0.11 m off crate left while it should stay in contact (in all 4 solves)
- modes 6–7: right_ee moves 0.10 m off crate right while it should stay in contact (in all 4 solves)
... and 13 smaller problems
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 23: right_ee is tilted 5° against banana right (cannot lie flat on it) (in all 3 solves)
- mode 23: right_ee moves 0.03 m off banana right while it should stay in contact (in all 3 solves)
- mode 23: left_ee is tilted 2° against banana left (cannot lie flat on it) (in all 3 solves)
... and 4 smaller problems
Repair probe: inserting walk(plan, 2) before mode 12 (right_sole released), before mode 1 (left_ee -> crate left, right_ee -> crate right) did not make the plan feasible; the fix is elsewhere.

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table_top = (2, 1)
    crate_top = (14, 1)

    def apply_phase(*updates: Dict[str, Tuple]) -> None:
        for update in updates:
            append_mode(plan, **update)

    lift_crate = (
        {"left_ee": (15, 1), "right_ee": (17, 1)},
        {"crate": free},
    )
    brace_and_mount_table = (
        {"crate": (6, 2, 1), "left_ee": free},
        {"left_ee": table_top, "right_ee": free},
        {"right_ee": table_top},
        {"right_sole": free},
        {"right_sole": table_top},
        {"left_sole": free},
        {"left_sole": table_top},
        {"left_ee": free, "right_ee": free},
    )
    mount_crate = (
        {"right_sole": free},
        {"right_sole": crate_top},
        {"left_sole": free},
        {"left_sole": crate_top},
    )
    load_left_and_grasp = (
        {"right_sole": free},
        {"right_sole": crate_top},
        {"left_ee": (9, 1), "right_ee": (11, 1)},
    )

    apply_phase(*lift_crate)
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 2))
    walk(plan, 2)
    apply_phase(*brace_and_mount_table)
    walk(plan, 2)
    apply_phase(*mount_crate)
    apply_phase(*load_left_and_grasp)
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
num_modes: 28; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 20 of 28 (left_sole -> table_short top); modes 0–19 solve on their own.', 'mode 10: left_ee is pushed 0.48 m into crate left (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 19; kso_first_infeasible_mode: 20; kso_break_event: left_sole -> table_short top

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 20 of 28 (left_sole -> table_short top); modes 0–19 solve on their own.
The 21-mode prefix failed 4 of 4 tries. Its violations:
- mode 10: left_ee is pushed 0.48 m into crate left (in all 4 solves)
- modes 14, 17: right_ee is tilted 7° against table_short top (cannot lie flat on it) (in all 4 solves)
- mode 17: left upper arm penetrates torso by 0.09 m (in all 4 solves)
... and 14 smaller problems
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 13: crate is pushed 0.58 m into table_short top (in all 3 solves)
- mode 13: crate penetrates table_short by 0.45 m (in all 3 solves)
Repair probe: walk(plan, 2) inserted right before mode 1 (left_ee -> crate left, right_ee -> crate right) made the whole plan KSO-feasible in one solve; try that edit.

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table = (2, 1)
    crate_top = (14, 1)
    free = ()

    walk(plan, 2)

    # Establish the table brace as the first foot lands on the crate.
    append_mode(plan, right_sole=free)
    append_mode(plan, right_sole=crate_top, left_ee=table)
    append_mode(plan, left_sole=free)
    append_mode(plan, left_sole=crate_top)

    # Keep the brace until the left foot reaches the tabletop.
    append_mode(plan, left_sole=free)
    append_mode(plan, left_sole=table)
    append_mode(plan, left_ee=free, right_ee=(17, 1))
    append_mode(plan, left_ee=(15, 1), right_sole=free)

    # Lift with both hands, then establish double support before placement.
    append_mode(plan, crate=free)
    append_mode(plan, right_sole=table)
    append_mode(plan, crate=(6, 2, 1))

    # Mount the resting crate and complete the grasp one hand at a time.
    append_mode(plan, left_ee=free, right_ee=free, right_sole=free)
    append_mode(plan, right_sole=crate_top, left_sole=free)
    append_mode(plan, left_sole=crate_top, left_ee=(9, 1))
    append_mode(plan, right_ee=(11, 1))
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
num_modes: 19; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 11 of 19 (left_ee -> crate left, right_sole released); modes 0–10 solve on their own.', 'modes 5–10: left_ee is tilted 73° against table_short top (cannot lie flat on it) (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 10; kso_first_infeasible_mode: 11; kso_break_event: left_ee -> crate left, right_sole released

Text feedback:
Solver feedback:
KSO infeasible: first break at mode 11 of 19 (left_ee -> crate left, right_sole released); modes 0–10 solve on their own.
The 12-mode prefix failed 4 of 4 tries. Its violations:
- modes 5–10: left_ee is tilted 73° against table_short top (cannot lie flat on it) (in all 4 solves)
- modes 5–6, 8–9: left_ee moves 0.65 m off table_short top while it should stay in contact (in all 4 solves)
- modes 2–6: left_sole is tilted 34° against floor surface (cannot lie flat on it) (in all 4 solves)
... and 30 smaller problems
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- mode 14: right_ee is pushed 0.16 m into crate right (in all 3 solves)
- mode 14: left upper arm penetrates torso by 0.11 m (in all 3 solves)
- mode 14: left forearm penetrates torso by 0.09 m (in all 3 solves)
... and 11 smaller problems
Repair probe: inserting walk(plan, 2) before mode 11 (left_ee -> crate left, right_sole released) did not make the plan feasible; the fix is elsewhere.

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
    """Use the crate as a step on the floor and again on the tabletop."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table_top = (2, 1)
    crate_top = (14, 1)

    walk(plan, 2)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_ee=table_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)

    # Keep the table brace until the leading foot is planted on the table.
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=table_top)
    append_mode(plan, left_ee=(), right_ee=(17, 1))
    append_mode(plan, left_ee=(15, 1))

    # Unload the crate before lifting it, then plant the trailing foot.
    append_mode(plan, right_sole=())
    append_mode(plan, crate=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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
num_modes: 23; goal_match: True; ik_feasible: True; to_converged: None; to_valid: None; to_cost: None; violations: []; kso_goal_mode: soft (hard target missed); to_status: pending

Text feedback:
KSO found the 23-mode plan feasible. If you are reading this, trajectory optimization (TO) did not finish within the evaluation time limit (TO time grows with plan length; 23 modes is about 23 s of motion). The plan is kinematically valid; TO was cut off, not failed, so keep its contacts and strategy (an identical plan would count as a duplicate).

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
    table_top = (2, 1)
    crate_top = (14, 1)

    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=table_top)

    # Lift the crate as the right foot leaves it.
    append_mode(plan, right_sole=(), crate=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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
is_duplicate: True; plan_hash: 7c11f4d16d8f21dfa10b13dcf9c869275e3ca3c5779a4e73c16f833334b7d2df; first_seen_gen: gen_11; violations: ['duplicate plan (hash 7c11f4d1; first seen gen_11)']

Text feedback:
Duplicate plan: this contact_mode_seq is identical to one evaluated at gen_11 (combined_score=0.00). Prior outcome: KSO infeasible on the full 15-mode plan (3 attempts); the break-point search did not finish within the time limit.. Propose a plan that differs from it.

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table_top = (2, 1)
    crate_top = (14, 1)

    def step_onto(surface: Tuple[int, int]) -> None:
        # Land the leading foot before lifting the trailing foot.
        for sole in ("right_sole", "left_sole"):
            append_mode(plan, **{sole: free})
            append_mode(plan, **{sole: surface})

    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=free)
    walk(plan, 2)

    # The tabletop carries the load while the hands guide the crate.
    append_mode(plan, crate=(6, 2, 2))
    walk(plan, 2)
    append_mode(plan, crate=(6, 2, 1), left_ee=free)

    # Transfer the palms to the tabletop and brace for the higher step.
    append_mode(plan, left_ee=table_top, right_ee=free)
    append_mode(plan, right_ee=table_top)
    step_onto(table_top)
    append_mode(plan, left_ee=free, right_ee=free)

    walk(plan, 2)
    step_onto(crate_top)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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
num_modes: 26; goal_match: True; ik_feasible: True; to_converged: False; to_valid: False; to_cost: 415.23; violations: ['mode 25: left_sole stays 2 cm off crate top; the planned contact is not made']; kso_goal_mode: soft (hard target missed); to_max_violation: 3.45; to_jerk_per_mode: 3188.03

Text feedback:
Solver feedback:
Trajectory optimization (TO) ran out of iterations without reaching a feasible trajectory; the trajectory is not physically valid:
- mode 25: left_sole stays 2 cm off crate top; the planned contact is not made


# Current program

Here is the current program we are trying to improve (you will need to propose a modification to it below):

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table_top = (2, 1)
    crate_top = (14, 1)
    crate_grip = {"left_ee": (15, 1), "right_ee": (17, 1)}
    crate_on_table = (6, 2, 1)

    # Carry the crate to a reachable staging position on the table.
    append_mode(plan, **crate_grip)
    append_mode(plan, crate=free)
    walk(plan, 3)
    append_mode(plan, crate=crate_on_table)
    append_mode(plan, left_ee=free, right_ee=free)

    # Brace on the table through the transfer from floor to tabletop.
    append_mode(plan, left_ee=table_top, right_ee=table_top)
    append_mode(plan, right_sole=free)
    append_mode(plan, right_sole=table_top, left_sole=free)
    append_mode(plan, left_sole=table_top)
    append_mode(plan, left_ee=free, right_ee=free)

    # Approach the staged crate, then guide it along the tabletop.
    walk(plan, 2)
    append_mode(plan, **crate_grip)
    append_mode(plan, crate=(6, 2, 2))
    walk(plan, 2)
    append_mode(plan, crate=crate_on_table)
    append_mode(plan, left_ee=free, right_ee=free)

    # Mount the aligned crate one foot at a time before grasping.
    for sole in ("right_sole", "left_sole"):
        append_mode(plan, **{sole: free})
        append_mode(plan, **{sole: crate_top})

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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
num_modes: 29; goal_match: True; ik_feasible: False; to_converged: None; to_valid: None; to_cost: None; violations: ['KSO infeasible: first break at mode 20 of 29 (left_sole released, right_sole -> table_short top); modes 0–19 solve on their own.', 'mode 20: right_ee is pushed 0.27 m into crate right (in all 4 solves)']; kso_goal_mode: soft (hard target missed); kso_feasible_through_mode: 19; kso_first_infeasible_mode: 20; kso_break_event: left_sole released, right_sole -> table_short top

Here is additional text feedback about the current program:

Solver feedback:
KSO infeasible: first break at mode 20 of 29 (left_sole released, right_sole -> table_short top); modes 0–19 solve on their own.
The 21-mode prefix failed 4 of 4 tries. Its violations:
- mode 20: right_ee is pushed 0.27 m into crate right (in all 4 solves)
- mode 20: right wrist penetrates crate by 0.05 m (in all 4 solves)
- modes 1, 5–7: right_ee is tilted 12° against crate right (cannot lie flat on it) (in 3 of 4 solves)
... and 12 smaller problems
(6 other problems appeared in only one solve each: solver noise, not necessarily a flaw of the plan)
Hint (gap): a contact that cannot be reached usually means the body is in the wrong place (walk closer, or put the object down somewhere it can rest)
Hint (collision): move the robot or the object so the bodies are clear of each other before making the contact
Hint (tilt): the face orientation cannot be matched; use a different face or approach direction
Full-plan solves additionally report (later modes; these may follow from the break above):
- modes 20, 23: right_ee is pushed 0.47 m into crate right (in all 3 solves)
- mode 28: right_ee is tilted 9° against banana right (cannot lie flat on it) (in all 3 solves)
- mode 28: crate should rest with its bottom face on table_short top but stays 0.11 m away from it (in all 3 solves)
... and 28 smaller problems
Repair probe: inserting walk(plan, 2) before mode 1 (left_ee -> crate left, right_ee -> crate right) did not make the plan feasible; the fix is elsewhere.


# Instructions

Make sure that the changes you propose are consistent with each other. For example, if you refer to a new config variable somewhere, you should also propose a change to add that variable.

Note that the changes you propose will be applied sequentially, so you should assume that the previous changes have already been applied when writing the SEARCH block.

# Task

Suggest a new idea to improve the performance of the code that is inspired by your expert knowledge of the considered subject.
Your goal is to maximize the `combined_score` of the program.
Describe each change with a SEARCH/REPLACE block.

IMPORTANT: Do not rewrite the entire program - focus on targeted improvements.
