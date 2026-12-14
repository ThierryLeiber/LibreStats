import sys
import os
from pathlib import Path

if __name__ == '__main__':
    try:
        os.environ['OMP_NUM_THREADS']='1'
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from ward import excel
        excel(sys.argv[1:])
    except Exception as exc:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0,str(exc),'LibreStats',0x40010)
