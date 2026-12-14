"""Vercel entry point: the whole API runs as one Python function.

Vercel serves the built web app itself (see ``vercel.json``), so only ``/api`` requests
arrive here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from saferide.api import create_app

app = create_app(frontend_dist=None)
