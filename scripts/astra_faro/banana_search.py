"""Astra proposes contact schedules as data. Only the independent gate runs FARO."""
import json
import math
from pathlib import Path
import sys

from client import dump

CHANNELS = ("left_sole", "right_sole", "left_ee", "right_ee", "crate")
SCENE = "motiondisco.banana_real"
WARM = ["pose", "velocities", "contacts"]


def schema(**properties):
    return dict(type="object", properties=properties, required=list(properties), additionalProperties=False)


STRING = dict(type="string")
SHAPE = schema(strategy=STRING, note=STRING, plans=dict(type="array", items=schema(
    modes=dict(type="array", items=STRING), warm=dict(type="string", enum=WARM),
    seconds=dict(type="number"))))


def signature(plan):
    def token(contact):
        if not contact:
            return "0"
        return "/".join(map(str, contact[:-1])) + ("s" if contact[-1] == 2 else "")
    return "|".join(" ".join(map(token, row)) for row in zip(*(plan[k] for k in CHANNELS)))


def parse(modes, scene):
    from plan_checks import schedule_errors
    if not isinstance(modes, list) or not 2 <= len(modes) <= 32:
        raise ValueError("Provide 2 to 32 complete rows including the initial mode")
    faces = {i for group in scene["faces"].values() for i, _, _ in group}
    own = {i for _, i, _ in scene["faces"]["crate"]}
    supports = faces - {i for i, _, _ in scene["faces"]["crate"]}
    plan = {key: [] for key in CHANNELS}
    for i, row in enumerate(modes):
        if not isinstance(row, str) or len(row.split()) != 5:
            raise ValueError(f"Mode {i} needs five space-separated contacts")
        for key, token in zip(CHANNELS, row.split()):
            contact = []
            if token != "0":
                slide = token.endswith("s")
                ids = list(map(int, token.removesuffix("s").split("/")))
                if key == "crate":
                    valid = len(ids) == 2 and ids[0] in own and ids[1] in supports
                else:
                    valid = len(ids) == 1 and ids[0] in faces
                if not valid:
                    raise ValueError(f"Invalid {key} contact {token} at mode {i}")
                contact = ids + [2 if slide else 1]
            plan[key].append(contact)
    if any(plan[k][0] != scene["initial"][k][0] for k in CHANNELS):
        raise ValueError("Incorrect initial contacts")
    if any(plan[k][-1] != v for k, v in scene["discrete_goal"].items()):
        raise ValueError("Incorrect final grasp")
    errors = schedule_errors(plan)
    if errors:
        raise ValueError(errors[0])
    return plan


def feedback(report):
    """Primal residual and the final constraint rows can refer to different iterates."""
    kso = report.get("kso", {})
    to = report.get("to", {})
    result = dict(stage=report.get("stage"), kso_max=kso.get("max_violation"))
    if to:
        result.update(status=to["status"], best_prim=to["best_prim"], final_max=to["max_violation"],
                      iterations=to["outer_iters"], stalled=to.get("stalled", False))
    issues = {}
    for v in (to or kso).get("violations", []):
        key = (v["mode"], v["subject"], v["family"], v.get("other", ""))
        issues.setdefault(key, v["value"])
    result["worst_rows"] = [list(k) + [round(v, 5) if isinstance(v, (int, float)) else v]
                            for k, v in list(issues.items())[:4]]
    if report.get("error") or report.get("process_exit") or to.get("fail_reason"):
        result["error"] = str(report.get("error") or to.get("fail_reason") or report["process_exit"])[:300]
    replay = report.get("best_replay")
    if replay:
        result["best_physics"] = {key: [replay["worst_physical"][key], replay["physical_locations"].get(key)]
                                  for key in replay["physical_failures"]} or "pass"
    return result


def archive(prior, retry):
    """Include Astra's own earlier plans and numeric KSO guesses only, no executable inputs."""
    records = []
    for root, folders in [(prior, sorted((prior / "turns").glob("*/*/report.json"))),
                          (retry, sorted(retry.glob("*/report.json")))]:
        job = json.loads((root / "status.json").read_text())["job"]
        for path in folders:
            report = json.loads(path.read_text())
            if report["scene"] != SCENE or report.get("cut") or "end_unix" not in report:
                continue
            req = json.loads(path.with_name("request.json").read_text())
            if req["hard_to"] is not True:
                continue
            diagnostics = path.with_name("best_diagnostics.json")
            if diagnostics.exists():
                report["best_replay"] = json.loads(diagnostics.read_text())
            records.append(dict(id=job + "/" + str(path.parent.relative_to(root)), plan=req["plan"],
                                warm=req["warm"], seconds=req["seconds"],
                                kso=req.get("kso") if report["kso"]["passed"] else None,
                                **feedback(report)))
    if not records:
        raise ValueError("Missing prior Astra attempts")
    return records


def rank(row):
    x = row.get("best_prim")
    return x if isinstance(x, (int, float)) and math.isfinite(x) else math.inf


def aligned_seed(sources, plan):
    """Interpolate keyframes between matching contact phases, preserving the initial pose."""
    if not sources:
        return None
    import numpy as np
    from route_reuse import interp_states, mode_alignment
    score, best = 0, None
    for original, seed in sources:
        match = mode_alignment(original, plan)
        if match is None:
            continue
        dst, src = match
        ratio = 2 * (len(dst) - 2) / (dst[-1] + src[-1])
        if ratio > score:
            score, best = ratio, (seed, dst, src)
    if not best:
        return None
    seed, dst, src = best
    times = np.interp(np.arange(len(plan["crate"]) + 1), dst, src)
    return {group: {k: interp_states(a, times).tolist() for k, a in states.items()}
            for group, states in seed.items()}


class Search:
    shape = SHAPE

    def __init__(self, history):
        self.rows = []
        self.seeds = []
        self.tried = set()
        by_plan = {}
        for row in sorted(history, key=rank):
            plan = row["plan"]
            key = signature(plan)
            if key not in self.tried:
                self.rows.append({**{k: v for k, v in row.items() if k not in ("plan", "kso")}, "plan": key})
                self.tried.add(key)
                by_plan[key] = self.rows[-1]
            elif "best_physics" in row:
                by_plan[key].setdefault("retries", []).append(
                    {k: row[k] for k in ("id", "best_prim", "final_max", "worst_rows", "best_physics")})
            if row.get("kso"):
                self.seeds.append((plan, row["kso"]))

    def prompt(self, scene, turn, seconds, notebook, recent):
        if scene["scene"] != SCENE:
            raise ValueError("This search is for Banana only")
        self.scene = scene
        top = sorted((r for r in self.rows if math.isfinite(rank(r))), key=rank)[:4]
        selected = {r["plan"]: r for r in top + self.rows[-10:]}
        others = [r["plan"] for r in self.rows if r["plan"] not in selected]
        return ("You are Astra. Find the first new Banana contact plan that passes full trajectory "
                "optimization (TO). Adjust your own prior schedules using the diagnostics. "
                "Propose 3 DISTINCT complete plans in priority order, strongest first. "
                "The first that passes KSO gets full TO, then you see the outcome and replan. "
                "Use the others as backups if KSO fails. Never repeat a tried plan. "
                "Vary actual support, release, loading, climb or grasp sequences. Explore new routes "
                "when local edits stall. Do not rely on timing-only changes. "
                "strategy and note are short public summaries of the edits and what to try next. "
                "No code.\n"
                "Each modes entry is one space-separated row in order left sole, right sole, "
                "left hand, right hand, crate. Use 0 for free, global face number for limbs, "
                "ownLocalFace/supportGlobalFace for crate. Contacts stick unless suffixed s for slide. "
                "Include row 0 '1 1 0 0 6/1'. Final hands must be 9 and 11. Always free a channel for "
                "at least one row before changing faces. Prefer compact plans, 2 to 32 rows total. "
                "History uses | between rows, return modes as a JSON array of row strings. "
                "seconds = nominal seconds per mode (0.4 to 2.0). warm = pose, velocities or contacts "
                "from KSO. Previous similar KSO keyframes are aligned automatically.\n"
                "Original start, hard XYZ goal, KSO <=0.01, 20 intervals per mode, final TO status 0 "
                "and max violation <=0.05. best_prim is the lowest primal residual, not convergence. "
                "worst_rows = [zero-based mode, body, family, other, value] at the final iterate. "
                "Inequalities include slack. best_physics is separate replay of a failed solve's best "
                "iterate. Physics alone does not count.\n"
                f"Turn {turn}, {int(seconds)} seconds left. Scene in SI units {json.dumps(scene)}\n"
                f"Best and recent tried plans {json.dumps(list(selected.values()))}\n"
                f"Other tried plans {json.dumps(others)}\n"
                + "\n".join(notebook)[-2000:] + "\n" + "\n".join(recent)[-3500:])

    def queue(self, folder, plans):
        messages, queue = [], []
        seen = set(self.tried)
        for i, proposal in enumerate(plans[:3]):
            try:
                plan = parse(proposal["modes"], self.scene)
                seconds, warm = proposal["seconds"], proposal["warm"]
                if not 0.4 <= seconds <= 2 or warm not in WARM:
                    raise ValueError("Invalid seconds or warm")
                key = signature(plan)
                if key in seen:
                    raise ValueError("Repeated contact plan, change the sequence")
                seen.add(key)
            except (TypeError, KeyError, ValueError) as err:
                messages.append(f"Proposal {i}: {err}")
                continue
            target = folder / f"{i:04d}"
            target.mkdir()
            dump(target / "request.json", dict(plan=plan, kso=aligned_seed(self.seeds, plan),
                                               warm=warm, seconds=seconds, iterations=450, hard_to=True))
            queue.append(target)
        if not queue:
            messages.append("No new valid plans. Return three different legal schedules.")
        return "\n".join(messages), queue

    def record(self, target, report):
        req = json.loads((target / "request.json").read_text())
        key = signature(req["plan"])
        row = dict(id=f"{target.parent.name}/{target.name}", plan=key, warm=req["warm"],
                   seconds=req["seconds"], **feedback(report))
        self.tried.add(key)
        self.rows.append(row)
        frames = target / "keyframes.json"
        if frames.exists() and report.get("kso", {}).get("passed"):
            self.seeds.insert(0, (req["plan"], json.loads(frames.read_text())))
        dump(target / "feedback.json", row)
        return row


if __name__ == "__main__":
    dump(Path(sys.argv[3]), archive(Path(sys.argv[1]), Path(sys.argv[2])))
