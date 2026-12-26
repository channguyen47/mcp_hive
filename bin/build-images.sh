#!/usr/bin/env bash
# Build reviewed images from their pinned official bases. Recording new local
# image IDs is a deliberate upgrade action, separate from applying manifests.
set -euo pipefail
repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo"
if [[ -z ${DOCKER_CONFIG:-} ]]; then
    export DOCKER_CONFIG="$repo/.local/docker-config"
    mkdir -p "$DOCKER_CONFIG"
    [[ -f "$DOCKER_CONFIG/config.json" ]] || printf '{}\n' > "$DOCKER_CONFIG/config.json"
fi
docker build --platform linux/amd64 -t ylan-mcp/reference:2026.12.18 images/reference
docker build --platform linux/amd64 -t ylan-mcp/dns:1 images/dns
docker build --platform linux/amd64 --target python -t ylan-mcp/serena-python:2.1.0 images/serena
docker build --platform linux/amd64 --build-context sample=samples/dotnet --target dotnet \
    -t ylan-mcp/serena-dotnet:2.1.0 images/serena
docker build --platform linux/amd64 -t ylan-mcp/dev:1 images/dev
docker pull mcr.microsoft.com/mssql/server:2022-latest@sha256:aa8b3d8c1fcfbc2613c30c9f47df4cdb83cca7d1af3793809be23d9268dc8aff
docker pull 'envoyproxy/envoy:distroless-v1.39.1@sha256:eb2c01c13125d1629637cb4e4cce7207009fb7cc2c8027f9742758549d15b6f4'
printf '\nBuild complete. Review image IDs and use bin/mcpctl lock-images to record them as an explicit upgrade.\n'
