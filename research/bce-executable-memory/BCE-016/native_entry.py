"""Install the already qualified R1 accounting adapter before loading bridge on Windows."""
import runpy, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
if sys.platform=='win32':
    sys.path.insert(0,str(HERE.parent/'BCE-013-R1'))
    import native_tests
    native_tests.selftest();native_tests.install()
runpy.run_path(str(HERE/'qualify.py'),run_name='__main__')
