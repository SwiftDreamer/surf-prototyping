#!/usr/bin/env bash
set -euo pipefail
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 && "$(uname -m)" == x86_64 ]] || {
    echo "Expected Ubuntu 24.04 x86_64" >&2
    exit 1
}
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
packages=(docker.io docker-compose-v2 nvidia-container-toolkit)
missing=()
for package in "${packages[@]}"; do
    if [[ "$(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true)" != "install ok installed" ]]; then
        missing+=("$package")
    fi
done
if [[ ${#missing[@]} -gt 0 ]]; then
    sudo apt-get update
    sudo apt-get install -y --no-install-recommends "${missing[@]}"
fi
sudo systemctl enable --now docker
if ! sudo docker info --format '{{json .Runtimes}}' | grep -q '"nvidia"'; then
    if [[ -n "$(sudo docker ps -q)" ]]; then
        echo "Configure the NVIDIA runtime between container sessions" >&2
        exit 1
    fi
    sudo nvidia-ctk runtime configure --runtime=docker
    sudo systemctl restart docker
fi
sudo docker version --format '{{.Server.Version}}'
sudo docker compose version
