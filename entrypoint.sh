#!/usr/bin/env bash
set -euo pipefail
export ISAAC_SIM_DIR=/isaac-sim
export ISAAC_LAB_DIR=/workspace/isaaclab
export WORKSPACE_DIR=/work
export PYTHONPATH="/work${PYTHONPATH:+:$PYTHONPATH}"
unset UV_PROJECT_ENVIRONMENT

case "${1:-bash}" in
    python|python3)
        shift
        exec /workspace/isaaclab/isaaclab.sh -p "$@"
        ;;
    isaaclab)
        shift
        exec /workspace/isaaclab/isaaclab.sh "$@"
        ;;
    *)
        exec "$@"
        ;;
esac
