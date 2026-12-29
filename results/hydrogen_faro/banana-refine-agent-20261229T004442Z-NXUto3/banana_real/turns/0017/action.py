import json, os

lines = []
def add(s=""):
    lines.append(str(s))

with open("/lab/seed/request.json") as f:
    sreq = json.load(f)
sreq_meta = {k: (list(v.keys()) if isinstance(v, dict) else v) for k, v in sreq.items() if k != "plan"}
add(f"SEED_REQ: {sreq_meta}")

with open("/lab/seed/report.json") as f:
    srep = json.load(f)
sto = srep.get("to", {})
add(f"SEED_KSO: {srep.get('kso')}")
add(f"SEED_TO: st={sto.get('status')} bp={sto.get('best_prim')} mv={sto.get('max_violation')} it={sto.get('outer_iters')} t={sto.get('seconds')} phys={sto.get('physical')}")
vios = sto.get("violations", [])
by_msf = {}
for v in vios:
    k = (v.get("mode"), v.get("subject"), v.get("family"))
    val = float(v.get("value", 0.0))
    prev_mx, prev_cnt = by_msf.get(k, (0.0, 0))
    by_msf[k] = (max(prev_mx, val), prev_cnt + 1)
add(f"SEED_VIOS (n={len(vios)}, top grouped):")
for (m, s, fam), (mx, cnt) in sorted(by_msf.items(), key=lambda x: -x[1][0])[:12]:
    add(f"  M{m:02d} {s} {fam}: max={mx:.4f} (n={cnt})")

hist_lines = []
for tdir in sorted(os.listdir("/history")):
    tp = f"/history/{tdir}"
    if not os.path.isdir(tp):
        continue
    for sub in sorted(d for d in os.listdir(tp) if os.path.isdir(f"{tp}/{d}")):
        dp = f"{tp}/{sub}"
        rp = f"{dp}/report.json"
        if not os.path.exists(rp):
            continue
        with open(f"{dp}/request.json") as f:
            rq = json.load(f)
        with open(rp) as f:
            rep = json.load(f)
        to = rep.get("to", {})
        phys = to.get("physical", {})
        pp = phys.get("pass") if isinstance(phys, dict) else phys
        vt = [(v.get("mode"), v.get("subject"), v.get("family"), round(float(v.get("value", 0)), 2)) for v in to.get("violations", [])[:3]]
        hist_lines.append(f"  {tdir}/{sub}: w={rq.get('warm')} s={rq.get('seconds')} pre={rq.get('presolve')} h={rq.get('hard_to')} it={rq.get('iterations')} wt={rq.get('weights')} -> st={to.get('status')} bp={to.get('best_prim')} mv={to.get('max_violation')} phys={pp} top={vt}")
add(f"HIST ({len(hist_lines)}):")
lines.extend(hist_lines)
add("LAB_FILES: " + str(sorted(os.listdir("/lab"))))

with open("/lab/t16_out.txt") as f:
    t16 = f.read()

if "best_run:" in t16:
    add("=== SEED_PKLS ===")
    add(t16[t16.find("best_run:"):])

if "FCF_EE:" in t16:
    end_fcf = t16.find("best_run:") if "best_run:" in t16 else len(t16)
    add("=== FCF_EE ===")
    add(t16[t16.find("FCF_EE:"):end_fcf])

if "TO_EVAL_SLIM:" in t16:
    end_te = t16.find("FCF_EE:") if "FCF_EE:" in t16 else len(t16)
    add("=== TO_EVAL_SLIM ===")
    add(t16[t16.find("TO_EVAL_SLIM:"):end_te])

out = "\n".join(lines)
with open("/lab/t17_out.txt", "w") as f:
    f.write(out)
print(f"T17_LEN={len(out)}")
print(out[:3350], flush=True)
