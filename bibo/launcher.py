"""Fast launcher for Bibo, used by bibo.cmd and the benchmark suite.

Running this script directly with ``python -S bibo/launcher.py`` skips the
site module and Python's ``runpy`` import (``python -m bibo``), so small
programs start faster. It runs the same command line as ``python -m bibo``.
"""

import os
import sys

_HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _HOME not in sys.path:
    sys.path.insert(0, _HOME)

from bibo.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
