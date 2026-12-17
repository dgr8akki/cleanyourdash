#!/usr/bin/env python3
"""cleanyourdash: clean up an Android car head unit, reversibly and without root."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dashlib.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
