"""Check CUDA, falling-body physics, and camera rendering."""

import faulthandler
import json
import traceback

import numpy as np
from isaacsim import SimulationApp

faulthandler.dump_traceback_later(180, repeat=True)
app = SimulationApp({"headless": True, "width": 640, "height": 480, "multi_gpu": False})
exit_code = 1

try:
    import isaaclab
    import torch
    from isaacsim.core.api import World
    from isaacsim.core.api.objects import DynamicCuboid
    from isaacsim.sensors.camera import Camera
    from pxr import UsdLux

    assert torch.arange(16, device="cuda").sum().item() == 120
    world = World(stage_units_in_meters=1.0)
    world.scene.add_default_ground_plane()
    light = UsdLux.DomeLight.Define(world.stage, "/World/light")
    light.CreateIntensityAttr(1000)
    cube = world.scene.add(
        DynamicCuboid(
            prim_path="/World/cube",
            name="cube",
            position=np.array([0.0, 0.0, 1.0]),
            size=0.3,
            color=np.array([0.9, 0.2, 0.1]),
        )
    )
    camera = Camera(
        prim_path="/World/camera",
        position=np.array([0.0, 0.0, 4.0]),
        orientation=np.array([2**-0.5, 0.0, 2**-0.5, 0.0]),
        resolution=(128, 128),
    )
    world.reset()
    camera.initialize()
    for _ in range(120):
        world.step(render=True)
    for _ in range(60):
        rgba = camera.get_rgba()
        if rgba is not None:
            break
        world.render()
    position, _ = cube.get_world_pose()
    assert rgba is not None, "Camera produced no frame"
    assert rgba.shape == (128, 128, 4), rgba.shape
    assert np.isfinite(rgba).all()
    assert rgba[:, :, :3].std() > 0, "Camera returned a constant image"
    assert 0.05 < position[2] < 0.4, position
    print(
        json.dumps(
            {
                "check": "passed",
                "torch": torch.__version__,
                "gpu": torch.cuda.get_device_name(),
                "isaaclab": isaaclab.__file__,
                "camera_shape": list(rgba.shape),
                "cube_z": float(position[2]),
            }
        ),
        flush=True,
    )
    exit_code = 0
except Exception:
    traceback.print_exc()
finally:
    faulthandler.cancel_dump_traceback_later()
    app.close(exit_code=exit_code)
