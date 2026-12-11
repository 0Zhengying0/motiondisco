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
The top of the low table is 0.73 m; the top of the crate on it is 1.03 m. Use the crate as the last foothold directly below the banana. Grasp the crate on its opposite side faces while both feet are supported, then free its floor contact, move it onto the table, and release the hands only after it is supported. Climb the table with hands braced and one foot grounded at a time; reposition on the table and then step onto the supported crate. Reach for the banana only after the stance is established. Try alternating which foot leads and using a hand brace during the first step onto the crate. Keep contact changes short and separate load transfer from releasing the last support. Avoid simultaneous two-foot flight and moving the crate under a planted foot.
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
num_modes: 1; goal_match: False; ik_feasible: None; to_converged: None; to_valid: None; to_cost: None; violations: ['discrete goal: left_ee final mode is (), expected (9, 1)', 'discrete goal: right_ee final mode is (), expected (11, 1)']

Text feedback:
The plan has 1 mode(s); IK requires at least 2 modes (an initial mode and at least one transition). Extend the plan by appending at least one more mode that differs from the initial one.

```python
# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    table_top = (2, 1)
    crate_top = (14, 1)

    def step_onto(sole: str, surface: Tuple[int, int]) -> None:
        # The other sole stays planted through lift and touchdown.
        append_mode(plan, **{sole: ()})
        append_mode(plan, **{sole: surface})

    # Approach in double-support-ready stance, then take the load with both hands.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 3)
    append_mode(plan, crate=(6, 2, 1))

    # Transfer the hands from the supported crate to the tabletop in sequence.
    append_mode(plan, left_ee=())
    append_mode(plan, left_ee=table_top, right_ee=())
    append_mode(plan, right_ee=table_top)
    step_onto("left_sole", table_top)
    step_onto("right_sole", table_top)

    # Free the hands so their sticking contacts do not pin the tabletop approach.
    append_mode(plan, left_ee=(), right_ee=())
    walk(plan, 3)

    # Brace on the crate for the first step, then free the hand before standing up.
    append_mode(plan, left_ee=crate_top)
    step_onto("right_sole", crate_top)
    append_mode(plan, left_ee=())
    step_onto("left_sole", crate_top)
    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))

    assert all(
        contact[-1] == 1
        for seq in plan.values()
        for contact in seq
        if contact
    )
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
Combined score to maximize: 0.50
num_modes: 30; goal_match: True; ik_feasible: True; to_converged: None; to_valid: None; to_cost: None; violations: []; kso_goal_mode: hard; to_status: pending

Text feedback:
KSO found the 30-mode plan feasible. If you are reading this, trajectory optimization (TO) did not finish within the evaluation time limit (TO time grows with plan length; 30 modes is about 30 s of motion). The plan is kinematically valid; TO was cut off, not failed, so keep its contacts and strategy (an identical plan would count as a duplicate).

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
    """Place the crate on the table and climb it to grasp the banana."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    table_top = (2, 1)
    crate_top = (14, 1)

    # Approach in double support at grasp time, then carry to the table edge.
    walk(plan, 2)
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 3)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Brace through the high step until both soles are on the table.
    append_mode(plan, left_ee=table_top, right_ee=table_top)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=table_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=table_top)
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition beside the crate and brace through the first footfall.
    walk(plan, 3)
    append_mode(plan, right_ee=table_top)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)
    append_mode(plan, right_ee=())
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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
Combined score to maximize: 0.50
num_modes: 29; goal_match: True; ik_feasible: True; to_converged: False; to_valid: False; to_cost: 1034.32; violations: ['mode 28: the motion is not dynamically consistent (it needs 10% of the body weight, 33 N, that no contact provides)']; kso_goal_mode: hard; to_max_violation: 21.05; to_jerk_per_mode: 23053.63

Text feedback:
Solver feedback:
Trajectory optimization (TO) ran out of iterations without reaching a feasible trajectory; the trajectory is not physically valid:
- mode 28: the motion is not dynamically consistent (it needs 10% of the body weight, 33 N, that no contact provides)
- mode 28: left_sole stays 3 cm off crate top; the planned contact is not made
- mode 28: waist_pitch_joint exceeds its torque-speed limit by 8%
- mode 16: robot left_ankle_roll_link penetrates table_short by 4 cm in the trajectory
- modes 7–9: in 2 of 3 steps a foot travels more than 0.8 m (up to 1.11 m, right_sole at mode 9); with normal 0.4 m steps a foot travels at most about 0.8 m. Too few steps for the distance or the turning. Give it about 2 more walking steps before mode 10 (crate set down on table_short top), e.g. walk(plan, 2)
- modes 19–21: in 1 of 3 steps a foot travels more than 0.8 m (up to 0.83 m, right_sole at mode 19); with normal 0.4 m steps a foot travels at most about 0.8 m. Too few steps for the distance or the turning. Give it about 2 more walking steps before mode 22 (right_ee -> table_short top), e.g. walk(plan, 2)


# Current program

Here is the current program we are trying to improve (you will need to propose a new program with the same inputs and outputs as the original program, but with improved internal implementation):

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
    """Place the crate on the table and climb it to grasp the banana."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}
    tabletop = (2, 1)
    crate_top = (14, 1)

    # Carry the crate toward the table, then set it down in double support.
    append_mode(plan, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(plan, crate=())
    walk(plan, 3)
    append_mode(plan, crate=(6, 2, 1))
    append_mode(plan, left_ee=(), right_ee=())

    # Brace on the table and bring the right foot up first.
    append_mode(plan, left_ee=tabletop, right_ee=tabletop)
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=tabletop)
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=tabletop)
    append_mode(plan, left_ee=(), right_ee=())

    # Reposition on the tabletop before stepping onto the supported crate.
    walk(plan, 3)
    append_mode(plan, right_ee=(17, 1))
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=crate_top)
    append_mode(plan, right_ee=())
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=crate_top)

    append_mode(plan, left_ee=(9, 1), right_ee=(11, 1))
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

Combined score to maximize: 0.50
num_modes: 26; goal_match: True; ik_feasible: True; to_converged: False; to_valid: False; to_cost: 449.62; violations: ['mode 25: the motion is not dynamically consistent (it needs 27% of the body weight, 88 N, that no contact provides)']; kso_goal_mode: hard; to_max_violation: 10.45; to_jerk_per_mode: 11692.65

Here is additional text feedback about the current program:

Solver feedback:
Trajectory optimization (TO) ran out of iterations without reaching a feasible trajectory; the trajectory is not physically valid:
- mode 25: the motion is not dynamically consistent (it needs 27% of the body weight, 88 N, that no contact provides)
- mode 25: right_sole stays 6 cm off crate top; the planned contact is not made
- mode 25: right_ee slides 5 cm on banana right although the contact is sticking
- mode 6: table_short penetrates crate by 8 cm in the trajectory


# Task

Rewrite the program to improve its performance on the specified metrics.
Provide the complete new program code.

IMPORTANT: Make sure your rewritten program maintains the same inputs and outputs as the original program, but with improved internal implementation.
