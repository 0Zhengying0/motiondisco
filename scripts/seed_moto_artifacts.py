"""Share immutable Vega Moto function hashes with a scene that is compiling on a node."""
import argparse
import ctypes
import errno
from pathlib import Path
import shutil
import tarfile
import tempfile


def seed(archive, target):
    # The solver can create exactly this hash concurrently. RENAME_NOREPLACE
    # makes the entire .so/manifest pair visible together and leaves any existing
    # directory, including an empty one still being compiled, exclusively its own.
    rename = ctypes.CDLL(None,use_errno=True).renameat2
    rename.argtypes = [ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    target.mkdir(parents=True,exist_ok=True)
    installed = 0
    with tempfile.TemporaryDirectory(prefix='.seed-',dir=target.parent) as temp:
        staging = Path(temp)
        with tarfile.open(archive, 'r:gz') as f:
            for member in f:
                path = Path(member.name)
                if '.moto_artifacts' not in path.parts or not member.isfile():
                    continue
                parts = path.parts[path.parts.index('.moto_artifacts')+1:]
                if len(parts) != 3 or '..' in parts or path.suffix not in {'.so','.json'}:
                    continue
                out = staging.joinpath(*parts)
                if (target/out.relative_to(staging).parent).exists():
                    continue
                out.parent.mkdir(parents=True,exist_ok=True)
                with f.extractfile(member) as src, out.open('wb') as dst:
                    shutil.copyfileobj(src,dst)
        for h in staging.glob('*/*'):
            if not any(h.glob('*.json')) or not any(h.glob('*.so')):
                continue
            dest = target / h.relative_to(staging)
            dest.parent.mkdir(exist_ok=True)
            if rename(-100,bytes(h),-100,bytes(dest),1) == 0:
                installed += 1
            elif ctypes.get_errno() != errno.EEXIST:
                raise OSError(ctypes.get_errno(), str(dest))
    return installed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('directory',type=Path)
    args = parser.parse_args()
    print(f'{args.directory}: {seed(args.archive,args.directory)} compiled hashes added')
