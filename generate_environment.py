"""
Run
exec(open("/project/generate_environment.py").read())
in IsaacSim Script Editor
"""
import os
from pathlib import Path

from isaacsim.core.api import World
from isaacsim.core.api.objects import FixedCuboid
import omni.usd
import numpy as np

# ==========================================
# CONFIGURATION
# ==========================================

SEED = 2026

ARENA_SIZE = 30.0

NUM_CUBOIDS = 100
NUM_WALLS = 20
NUM_U_SHAPES = 10

CLEARANCE = 0.3

rng = np.random.default_rng(SEED)

# ==========================================
# CREATE WORLD
# ==========================================

if World.instance() is not None:
    World.instance().clear_instance()

world = World()

GREEN = np.array([0.05, 0.8, 0.05])
YELLOW = np.array([0.65, 0.60, 0.25])
BLUE = np.array([0.05, 0.45, 0.8])
GREY = np.array([0.7, 0.7, 0.7])

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def create_cuboid(name, x, y, length, width,
                  height, angle, color, z=None):

    if z is None:
        z = height / 2

    # Rotation around the vertical Z-axis
    orientation = np.array([
        np.cos(angle / 2),
        0,
        0,
        np.sin(angle / 2)
    ])

    world.scene.add(
        FixedCuboid(
            prim_path=f"/World/{name}",
            name=name,
            position=np.array([x, y, z]),
            scale=np.array([length, width, height]),
            orientation=orientation,
            color=color
        )
    )


# Keep track of occupied regions
occupied = []


def random_position(radius):

    limit = ARENA_SIZE / 2 - radius - CLEARANCE

    if limit <= 0:
        return None

    for attempt in range(500):

        x, y = rng.uniform(-limit, limit, size=2)

        # Check for overlap with existing obstacles
        valid = all(
            np.hypot(x - ox, y - oy)
            >= radius + other_radius + CLEARANCE
            for ox, oy, other_radius in occupied
        )

        if valid:
            occupied.append((x, y, radius))
            return x, y

    return None


# ==========================================
# GROUND AND BOUNDARY WALLS
# ==========================================

create_cuboid(
    "Ground", 0, 0,
    ARENA_SIZE, ARENA_SIZE, 0.2,
    0, GREY, z=-0.1
)

half = ARENA_SIZE / 2

for i, (x, y, angle) in enumerate([
    (0, half, 0),
    (0, -half, 0),
    (half, 0, np.pi / 2),
    (-half, 0, np.pi / 2)
]):
    create_cuboid(
        f"Boundary_{i}", x, y,
        ARENA_SIZE, 0.2, 3.0,
        angle, GREY
    )

# ==========================================
# U-SHAPED OBSTACLES
# ==========================================

u_count = 0

for i in range(NUM_U_SHAPES):

    length = rng.uniform(1.5, 2.5)
    depth = rng.uniform(1.0, 2.0)
    height = rng.uniform(1.0, 2.5)
    thickness = 0.15

    radius = np.hypot(length, depth) / 2 + thickness

    position = random_position(radius)

    if position is None:
        continue

    x, y = position
    angle = rng.uniform(0, 2 * np.pi)

    # Three walls in local coordinates
    parts = [
        (0, -depth / 2, length, thickness),
        (-length / 2, 0, thickness, depth),
        (length / 2, 0, thickness, depth)
    ]

    for j, (lx, ly, l, w) in enumerate(parts):

        # Rotate local coordinates
        wx = x + lx * np.cos(angle) - ly * np.sin(angle)
        wy = y + lx * np.sin(angle) + ly * np.cos(angle)

        create_cuboid(
            f"U_{i}_{j}", wx, wy,
            l, w, height, angle, BLUE
        )

    u_count += 1

# ==========================================
# RANDOM WALLS
# ==========================================

wall_count = 0

for i in range(NUM_WALLS):

    length = rng.uniform(1.5, 4.0)
    width = 0.15
    height = rng.uniform(1.0, 3.0)

    radius = np.hypot(length, width) / 2

    position = random_position(radius)

    if position is None:
        continue

    x, y = position
    angle = rng.uniform(0, 2 * np.pi)

    create_cuboid(
        f"Wall_{i}", x, y,
        length, width, height,
        angle, YELLOW
    )

    wall_count += 1

# ==========================================
# RANDOM CUBOID OBSTACLES
# ==========================================

cuboid_count = 0

for i in range(NUM_CUBOIDS):

    length = rng.uniform(0.3, 0.7)
    width = rng.uniform(0.3, 0.7)
    height = rng.uniform(0.8, 3.5)

    radius = np.hypot(length, width) / 2

    position = random_position(radius)

    if position is None:
        continue

    x, y = position
    angle = rng.uniform(0, 2 * np.pi)

    create_cuboid(
        f"Cuboid_{i}", x, y,
        length, width, height,
        angle, GREEN
    )

    cuboid_count += 1

# ==========================================
# SAVE ENVIRONMENT
# ==========================================

world.reset()

stage = omni.usd.get_context().get_stage()
output_dir = Path(os.environ.get("GENERATE_ENV_DIR", "/project"))
output_dir.mkdir(parents=True, exist_ok=True)
output_path = output_dir / f"random_environment_{SEED}.usd"
stage.GetRootLayer().Export(str(output_path))

print("\n--- ENVIRONMENT GENERATED ---", flush=True)
print(f"Seed: {SEED}", flush=True)
print(f"Cuboids: {cuboid_count}", flush=True)
print(f"Walls: {wall_count}", flush=True)
print(f"U-shaped obstacles: {u_count}", flush=True)
print(f"Saved to {output_path}", flush=True)
