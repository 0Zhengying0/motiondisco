"""Post-run aggregation, including missing tasks and Slurm-level costs. Host Python only."""
import csv
import json
import re
from pathlib import Path
import subprocess
import sys


def load(path):
    if path.exists():
        return json.loads(path.read_text())
    return {}


def accounting(root, job):
    fields = "JobID,State,ExitCode,Submit,Start,End,ElapsedRaw,AllocCPUS,CPUTimeRAW,TotalCPU,MaxRSS,AllocTRES"
    try:
        proc = subprocess.run(["sacct", "-j", job, "-P", "-o", fields], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, encoding="utf-8")
        (root / "slurm.psv").write_text(proc.stdout)
        return {r["JobID"]: r for r in csv.DictReader(proc.stdout.splitlines(), delimiter="|")}
    except (OSError, subprocess.SubprocessError) as e:
        (root / "slurm_error.txt").write_text(str(e))
        return {}


def telemetry(path, until):
    data = []
    if path.is_file():
        with path.open() as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                    if row["event"] == "gpu_sample" and (until is None or row["unix_s"] <= until):
                        data.append(row)
                except (KeyError, ValueError):
                    continue
    use = [r["gpu_util_pct"] for r in data if r.get("gpu_util_pct") is not None]
    memory = [r["vram_used_mib"] for r in data if r.get("vram_used_mib") is not None]
    return dict(gpu_samples=len(data), gpu_model=data[0]["gpu_model"] if data else None,
                mean_gpu_util_pct=sum(use)/len(use) if use else None, peak_vram_mib=max(memory, default=None))


def summarize(root, job, records):
    rows = []
    with (root / "source/qwen_campaign.tsv").open() as stream:
        tasks = list(csv.DictReader(stream, delimiter="\t"))
    for i, t in enumerate(tasks):
        if i == 3:
            continue
        name = t["scene"].split(".")[-1]
        folder = root / name
        key = f"{job}_{i}"
        slurm = records.get(key, {})
        end = load(folder / "exit.json")
        status = load(folder / "first_success.json") or load(folder / "status.json")
        first = status.get("first_success") or {}
        spent = status.get("spent", {})
        result = status.get("solution")
        if first:
            report = load(folder / result / "report.json")
            if not (report.get("accepted") and all((folder / result / f).is_file()
                    for f in ("plan.json", "ik_run.pkl", "to_run.pkl"))):
                raise ValueError(f"{name} incomplete solution")
        state = status.get("state", "no_record")
        if not first and state not in ("budget_exhausted", "error", "stopped_model_errors"):
            state = "interrupted" if status else "not_started_or_setup_failed"
        elapsed = float(slurm["ElapsedRaw"]) if slurm.get("ElapsedRaw") else (
            end["end"]-end["start"] if end else None)
        usage = spent.get("usage", {})
        billing = re.search(r"(?:^|,)billing=([\d.]+)", slurm.get("AllocTRES", ""))
        rate = float(billing.group(1)) if billing else None
        sample = telemetry(folder / "gpu.jsonl", first.get("as_of_unix"))
        checks = [load(p) for p in folder.glob("turns/*/*/report.json")]
        rows.append(dict(scene=name, job=key, state=state, solution=name+"/"+result if result else None,
                         first_success_s=first.get("elapsed_s"), first_experiment_s=first.get("experiment_s"),
                         first_calls=first.get("model_calls"), first_gpu_hours=first.get("allocated_gpu_hours"),
                         first_billing_unit_hours=rate*first["elapsed_s"]/3600 if first and rate is not None else None,
                         first_cpu_hours=first.get("allocated_cpu_hours"), first_cpu_used_s=first.get("runner_and_children_cpu_s"),
                         calls=spent.get("model_calls"), completed_calls=spent.get("completed_calls"),
                         unmetered_calls=spent.get("unmetered_calls"), setup_s=spent.get("setup_s"),
                         input_tokens=usage.get("input_tokens"), cached_input_tokens=usage.get("cached_input_tokens"),
                         output_tokens=usage.get("output_tokens"), reasoning_tokens=usage.get("reasoning_output_tokens"),
                         currency_cost=spent.get("currency_cost"),
                         validation_attempts=spent.get("attempted_validations"),
                         kso_pass=sum(bool(c.get("kso", {}).get("passed")) for c in checks),
                         to_pass=sum(bool(c.get("to", {}).get("passed")) for c in checks),
                         slurm_state=slurm.get("State"), exit_code=end.get("exit_code"),
                         total_gpu_hours=elapsed/3600 if elapsed is not None else None,
                         total_billing_unit_hours=elapsed*rate/3600 if rate is not None and elapsed is not None else None,
                         allocation=slurm.get("AllocTRES"), total_cpu_time=slurm.get("TotalCPU"),
                         peak_rss=records.get(key+".batch", {}).get("MaxRSS"), **sample))
    if len(rows) != 8:
        raise ValueError("Expected eight paper scenes")
    with (root / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (root / "summary.json").write_text(json.dumps(rows, indent=2)+"\n")
    print(sum(r["state"] == "success" for r in rows), "of", len(rows), "scenes verified")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    job = sys.argv[2]
    summarize(root, job, accounting(root, job))
