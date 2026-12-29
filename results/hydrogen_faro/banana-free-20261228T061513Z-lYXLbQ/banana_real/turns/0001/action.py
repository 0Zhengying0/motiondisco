import inspect
import json
import os
import lab
from lab import *

print("=== LAB.PY SOURCE ===")
print(inspect.getsource(lab))

print("\n=== TASK DETAILS ===")
print("type(task):", type(task))
print("dir(task):", [a for a in dir(task) if not a.startswith("_")])
try:
    for k in dir(task):
        if not k.startswith("_") and not callable(getattr(task, k)):
            v = getattr(task, k)
            s = repr(v)
            if len(s) > 400:
                s = s[:400] + "..."
            print(f"  task.{k} = {s}")
except Exception as e:
    print("task inspect error:", e)

print("\n=== INITIAL MODE ===")
p0 = get_initial_mode()
print("p0:", p0)

print("\n=== FILES IN /lab ===")
print(os.listdir("/lab") if os.path.exists("/lab") else "no /lab")

print("\n=== ROBOT / FARO INSPECTION ===")
try:
    import faro
    print("faro file:", faro.__file__)
except Exception as e:
    print("faro import err:", e)

try:
    scene = getattr(task, "scene", None) or getattr(lab, "scene", None)
    print("scene:", type(scene), dir(scene) if scene else None)
except Exception as e:
    print("scene err:", e)
