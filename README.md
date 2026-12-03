# SURF prototyping

Isaac Sim 6.2 (rc.14) and Isaac Lab 3.0 on a SURF Ubuntu 24.04 CUDA VM, with Python 3.12.14, PyTorch 2.11 (CUDA 13.0) and uv 0.12.9. Code and saved scenes live in `project/`, mounted at `/work`; caches live in `.state/`.

## Laptop

Clone [this repository](https://github.com/SwiftDreamer/surf-prototyping) or download its ZIP and extract it on your laptop. Open a terminal in the checkout.

Use Python 3.10+ and OpenSSH on Linux or Windows. On Windows, enable **OpenSSH Client** in Optional Features if `ssh` is missing, and install Python with the `py` command available in PowerShell. The laptop needs no Python packages, Docker or WSL.
Windows should be supported but it's currently only tested with Ubuntu 24.04. Feel free to patch any issues or contribute otherwise.

Add the VM to `~/.ssh/config` (`%USERPROFILE%\.ssh\config` on Windows):

```sshconfig
Host surf
    HostName VM_IP
    User SRC_USERNAME
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes
```

Use the IP and username shown by SURF, and the private key matching the public key registered with your SURF account. Check that `ssh surf` connects, then `exit` back to your laptop.

## Server setup

Connect to the VM from your laptop:

```text
ssh surf
```

These commands work in Bash and PowerShell. Once connected, run on the VM:

```bash
git clone https://github.com/SwiftDreamer/surf-prototyping.git ~/surf-prototyping
cd ~/surf-prototyping
./setup-host.sh
./sim setup
./sim check
```

The host script installs Docker and NVIDIA Container Toolkit from Ubuntu and the CUDA package repository supplied by SURF. It keeps the installed GPU driver. It uses sudo for Docker, so there is no group change or logout step.

The initial image download is about 17 GB. Allow 60 GB free disk space for the image, build and caches. The check runs CUDA, drops a cube, and renders a camera frame. The first launch compiles shaders and takes longer.

Containers run with your UID/GID, so files written under `/work` remain yours.

## Run code

Put a project under `project/`, or set `SURF_PROJECT=/absolute/path` in `.env` (`~/surf-prototyping/.env` on the VM) to use an existing checkout. Paths passed to the container are relative to `/work`. Use separate training and editor sessions; stop the editor with `./sim stop` before training, and let the job finish before starting the editor again.

```bash
./sim python my_script.py
./sim isaaclab train --rl_library rsl_rl --task Isaac-Cartpole \
    --num_envs 64 --max_iterations 100 physics=isaacsim_physx
./sim shell
```

`python` loads Isaac Lab's environment and Isaac Sim's library paths. The image already includes PyTorch and the Lab training libraries. Use `./sim uv --version` to check uv. Extra packages go in `requirements.txt`; run `./sim setup` to rebuild. The build constrains packages already supplied by NVIDIA, so a conflicting dependency fails instead of replacing the simulator's PyTorch or NumPy.

Save results under `/work`. Container removal leaves that directory and the caches intact.

## Stream the editor

On the VM:

```bash
./sim stream
./sim logs
```

The first launch can take a few minutes. Install NVIDIA's [WebRTC Streaming Client](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/manual_livestream_clients.html) on your laptop; on Ubuntu, use its `.deb` package.

Start the helper from your laptop's checkout. On Linux:

```bash
python3 connect.py surf
```

On Windows, in PowerShell:

```powershell
py -3 .\connect.py surf
```

Keep this terminal open. If the repo has a different location on the VM, pass `--path path/to/connect.py`; the path is relative to your remote home directory.

Close any existing WebRTC client, then launch it with loopback connections enabled. On Linux, in a second terminal:

```bash
isaacsim-webrtc-streaming-client --allow-loopback-in-peer-connection
```

On Windows, use the executable path from the client's shortcut **Target**:

```powershell
& "C:\path\to\Isaac Sim WebRTC Streaming Client.exe" --allow-loopback-in-peer-connection
```

You can append `--allow-loopback-in-peer-connection` after the closing quote in the shortcut's **Target** to open the client normally next time.

Set the server to `127.0.0.1`, signaling port to `49100`, and media port to `47998`. One viewer can connect at a time. If the client cannot connect during startup, wait a minute and retry.

The helper carries signaling and video through SSH. The VM's streaming ports are bound to loopback; no public streaming ports need opening. The TCP tunnel can add latency. Keep the helper running while you use the editor. Ctrl+C disconnects and leaves the editor running. Restart the helper when you reopen the client.

Save scenes under `/work`. To stop the editor, on the VM:

```bash
./sim stop
```

`./sim status` lists containers. Stopping the editor leaves the VM running; pause the workspace in SURF when you are done using it.

## Changes and other machines

Clone the repo on another Ubuntu 24.04 CUDA VM, run the same setup commands, then run the check there. Each developer should use their own checkout and project directory. The editor uses one GPU and fixed local ports, so only one editor can run on a VM at a time.

Image digests are in `versions.env`. Change them deliberately, rebuild, and rerun the checks before copying a new setup to other machines. Updating files or rebuilding leaves running containers on their existing image; stop the editor before starting it with the new build.
