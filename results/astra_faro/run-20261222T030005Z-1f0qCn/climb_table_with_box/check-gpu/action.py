import ctypes,sys,os
if os.environ['MOTIONDISCO_SOLVER_DEVICE']=='geometry':
    assert ctypes.CDLL(sys.prefix+'/lib/libmotiondisco_geometry.so').md_geometry_probe()
from lab import *
print(task.scene.name, 'lab ready', os.environ['MOTIONDISCO_SOLVER_DEVICE'])
