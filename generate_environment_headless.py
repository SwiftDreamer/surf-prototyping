"""Runs the environment generator in a headless Isaac Sim session."""

from __future__ import annotations

import os
import runpy
from pathlib import Path

from isaacsim import SimulationApp

os.environ["GENERATE_ENV_DIR"] = "/work"
app = SimulationApp({"headless": True})

try:
    runpy.run_path(
        str(Path(__file__).with_name("generate_environment.py")),
        run_name="__main__",
    )
finally:
    app.close()
