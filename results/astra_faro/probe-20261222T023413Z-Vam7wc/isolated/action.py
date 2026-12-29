from lab import *
p=get_initial_mode()
append_mode(p)
ok, data, stats, solver=probe(p)
print("Direct FARO KSO in isolated workspace", ok, stats["max_violation"])
