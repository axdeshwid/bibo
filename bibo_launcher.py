"""Fast launcher for Bibo, used by bibo.cmd and the benchmark suite.

Running this script directly with ``python -S bibo_launcher.py`` skips the
site module and Python's ``runpy`` import (``python -m bibo``), so small
programs start faster. It runs the same command line as ``python -m bibo``.
"""

import sys

from bibo.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
