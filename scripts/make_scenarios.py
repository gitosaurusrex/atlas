#!/usr/bin/env python3
"""Generate scenario projects by seed range (Ask ATLAS §6.2). Same as `pewa scenarios make`.

    uv run python scripts/make_scenarios.py --seeds 1-80
"""

import sys

from pewa.cli import app

if __name__ == "__main__":
    sys.exit(app(["scenarios", "make", *sys.argv[1:]]))
