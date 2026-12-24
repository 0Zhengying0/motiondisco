"""Run experimental Python with node-local storage and read-only FARO and solver reports."""
import os
from pathlib import Path
import sys


def command(scratch, history, outbox, program, gpu=True):
    env = os.environ
    args = ["/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
            "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc", "--ro-bind", "/sys", "/sys",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/dev/shm"]
    for entry in ("bin", "sbin", "lib", "lib64"):
        args += ["--symlink", "usr/"+entry, "/"+entry]
    for entry in ("env", "app", "python", "src", "acados", "bin"):
        path = str(scratch / entry)
        args += ["--ro-bind", path, path]
    if gpu:
        number = env.get("SLURM_JOB_GPUS", "")
        if number.isdigit() and Path("/dev/nvidia"+number).exists():
            for dev in ("nvidiactl", "nvidia-uvm", "nvidia-uvm-tools", "nvidia"+number):
                path = "/dev/"+dev
                if Path(path).exists():
                    args += ["--dev-bind", path, path]
        else:
            gpu = False
    args += ["--bind", str(scratch / "lab"), "/lab", "--ro-bind", str(history), "/history",
             "--bind", str(outbox), "/send", "--ro-bind", str(program), "/action.py",
             "--chdir", "/lab", "--clearenv"]
    keep = ("PYTHONPATH", "LD_LIBRARY_PATH", "CONDA_PREFIX", "ACADOS_SOURCE_DIR", "ACADOS_EXT_FUN_COMPILE_FLAGS", "MOTO_CXX_COMPILER",
            "MOTO_EIGEN_INCLUDE_DIR", "MOTO_SYNC_CODEGEN", "MUJOCO_GL", "MPLBACKEND", "OMP_NUM_THREADS",
            "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONUNBUFFERED", "PYTHONNOUSERSITE",
            "MOTIONDISCO_SEED", "PYTHONHASHSEED", "MOTIONDISCO_PERFORMANCE")
    safe = {k: v for k, v in env.items() if k in keep or k.startswith("SHINKA_")}
    safe.update(PATH=env["CONDA_PREFIX"]+"/bin:/usr/bin:/bin", TMPDIR="/tmp", XDG_CACHE_HOME="/tmp",
                MPLCONFIGDIR="/tmp/matplotlib",
                ASTRA_OUTBOX="/send", MOTIONDISCO_SOLVER_DEVICE="geometry" if gpu else "cpu",
                PYTHONPATH=env["PYTHONPATH"]+":/lab", LANG="C.UTF-8")
    for k, v in safe.items():
        args += ["--setenv", k, v]
    return args + [sys.executable, "-P", "-c",
                   "import runpy,random,numpy as np; from shinka.performance import capture; "
                   "random.seed(42); np.random.seed(42)\n"
                   "with capture('/send/probes.jsonl'): runpy.run_path('/action.py',run_name='__main__')"]
