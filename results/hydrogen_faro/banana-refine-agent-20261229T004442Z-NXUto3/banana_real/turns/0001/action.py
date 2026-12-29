import os, json, pickle, inspect
import numpy as np
import lab

lines = []
def log(s=""):
    lines.append(str(s))

log("=== DIRS ===")
for d in ["/lab", "/lab/seed", "/history"]:
    log(f"{d}: {sorted(os.listdir(d)) if os.path.exists(d) else 'missing'}")

try:
    import faro
    fdir = os.path.dirname(faro.__file__)
    log(f"faro dir: {fdir} -> {sorted(os.listdir(fdir))}")
except Exception as e:
    log(f"faro import err: {e}")

log("=== LAB.PY ===")
lab_file = inspect.getfile(lab)
log(f"lab.__file__ = {lab_file}")
with open(lab_file, "r") as f:
    lab_src = f.read()
for i, l in enumerate(lab_src.splitlines(), 1):
    log(f"{i:3d}: {l}")

log("=== TASK & HARD ===")
for name in ["task", "hard"]:
    if hasattr(lab, name):
        val = getattr(lab, name)
        log(f"lab.{name}: type={type(val).__name__}")
        if hasattr(val, "__dict__"):
            for k, v in vars(val).items():
                log(f"  {k}: {repr(v)[:180]}")
        elif isinstance(val, dict):
            log(f"  keys={list(val.keys())}")
        else:
            log(f"  {repr(val)[:300]}")

log("=== SEED JSONS ===")
for fn in ["request.json", "report.json", "plan.json"]:
    p = f"/lab/seed/{fn}"
    if os.path.exists(p):
        with open(p) as f:
            data = json.load(f)
        if fn == "plan.json" and isinstance(data, dict):
            chs = list(data.keys())
            n_modes = len(data[chs[0]]) if chs else 0
            log(f"plan.json channels={chs}, n_modes={n_modes}")
            for m in range(n_modes):
                row = {c: data[c][m] for c in chs}
                log(f"  M{m:02d}: {row}")
        else:
            log(f"{fn}: {json.dumps(data, separators=(',', ':'))}")

log("=== SEED PKLS ===")
for fn in ["ik_run.pkl", "best_run.pkl", "to_run.pkl"]:
    p = f"/lab/seed/{fn}"
    if os.path.exists(p):
        with open(p, "rb") as f:
            obj = pickle.load(f)
        log(f"{fn}: type={type(obj).__name__}")
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, np.ndarray):
                    mn = float(np.nanmin(v)) if v.size else 0.0
                    mx = float(np.nanmax(v)) if v.size else 0.0
                    log(f"  {k}: ndarray {v.shape} {v.dtype} finite={bool(np.all(np.isfinite(v)))} min={mn:.3g} max={mx:.3g}")
                elif isinstance(v, dict):
                    sub = {sk: (list(sv.shape) if isinstance(sv, np.ndarray) else type(sv).__name__) for sk, sv in v.items()}
                    log(f"  {k}: dict {sub}")
                elif isinstance(v, (list, tuple)):
                    log(f"  {k}: {type(v).__name__} len={len(v)} sample={repr(v[:2])[:120]}")
                else:
                    log(f"  {k}: {repr(v)[:180]}")

full_txt = "\n".join(lines)
with open("/lab/turn1_info.txt", "w") as f:
    f.write(full_txt)

print(f"Saved {len(lines)} lines ({len(full_txt)} chars) to /lab/turn1_info.txt")
print(full_txt)
