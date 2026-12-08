"""Select the FARO linear solver and count its completed CUDA calls."""
from contextlib import contextmanager
import ctypes
from functools import lru_cache
import os
from pathlib import Path
import sys

from shinka.performance import event


def _library_path():
    return Path(sys.prefix) / "lib" / "libmotiondisco_cuda.so"


def solver_device():
    mode = os.environ.get("MOTIONDISCO_SOLVER_DEVICE")
    if mode is None:
        gpu_visible = (os.path.exists("/dev/nvidiactl")
                and os.environ.get("CUDA_VISIBLE_DEVICES", "0") not in ("", "-1", "NoDevFiles")
                and (Path(sys.prefix) / "lib/libmotiondisco_geometry.so").is_file())
        return "geometry" if gpu_visible else "cpu"
    if mode not in ("cpu", "cuda", "geometry"):
        raise ValueError(f"Unknown MOTIONDISCO_SOLVER_DEVICE {mode!r}")
    return mode


def uses_cuda():
    return solver_device() != "cpu"


@lru_cache(maxsize=1)
def _cuda_counter():
    process = ctypes.CDLL(None)
    if not hasattr(process, "motiondisco_cuda_calls"):
        # Existing ELF relocations in a caller's native modules cannot be
        # redirected after loading. The launcher handles that import order.
        mappings = Path("/proc/self/maps").read_text()
        if any(name in mappings for name in ("/libmoto.so", "/libhpipm.so", "/libblasfeo.so")):
            raise RuntimeError("FARO native libraries already loaded. Start this interpreter "
                               "with scripts/with_faro_solver.sh to select CUDA.")
        library = ctypes.CDLL(str(_library_path()), mode=ctypes.RTLD_GLOBAL)
    else:
        library = process
    if not library.motiondisco_cuda_probe():
        raise RuntimeError("FARO could not run its CUDA device probe")
    count = library.motiondisco_cuda_calls
    count.restype = ctypes.c_ulonglong
    return count


def prepare_linear_solver():
    """Publish the CUDA symbols before importing HPIPM or Moto."""
    if solver_device() == "cuda":
        _cuda_counter()


@contextmanager
def linear_solves(stage):
    if solver_device() != "cuda":
        yield
        return
    count = _cuda_counter()
    before = count()
    try:
        yield
    finally:
        completed = count() - before
        print(f"[{stage}] CUDA linear algebra calls completed: {completed}", flush=True)
        event("cuda_linear_solves", stage=stage, calls=completed)


def configure_geometry(task):
    if not uses_cuda():
        return
    from cuda_geometry import BatchedCollisionManager, supports
    if supports(task.scene):
        task.collision_mgr = BatchedCollisionManager(task.scene, task.collision_index)
    else:
        import warnings
        warnings.warn("FARO will use its CPU collision manager for this robot joint or object type.",
                      RuntimeWarning, stacklevel=2)
