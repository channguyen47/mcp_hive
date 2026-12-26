#!/usr/bin/env bash
# Install the pinned YLAN build beside this repository, without sudo.
set -euo pipefail
repo=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
version=0.81.0
commit=51210b7eb9c7682421f20e44aed7f76d38fbe3df
go_version=1.27.5
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || { echo 'Linux amd64 required' >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
fetch_verified() {
    local url=$1 target=$2 checksum=$3
    curl --fail --location --silent --show-error --retry 3 "$url" -o "$target"
    printf '%s  %s\n' "$checksum" "$target" | sha256sum --check
}
# Verify the official release artifact with its independently recorded digest.
fetch_verified "https://github.com/stacklok/toolhive/releases/download/v$version/toolhive_${version}_linux_amd64.tar.gz" \
    "$work/release.tgz" 1992a930a66dbea44bbe4c58a764ecaf35fb1f8c3d4c0a0576eebf0191c5a6ad
# Build the reviewed patch from the pinned upstream source archive.
fetch_verified "https://codeload.github.com/stacklok/toolhive/tar.gz/refs/tags/v$version" \
    "$work/source.tgz" 5ef1cc90d7c2705d818b6c3203786c61a7b169c5fb87b6a22b587d88cf49fd77
fetch_verified "https://go.dev/dl/go${go_version}.linux-amd64.tar.gz" \
    "$work/go.tgz" 174b28eaedab04ef98bf14ee72d24122d14f66fcde618c76028b61d9f88fff91
mkdir "$work/source"
tar -xzf "$work/source.tgz" -C "$work/source" --strip-components=1
tar -xzf "$work/go.tgz" -C "$work"
patch -d "$work/source" -p1 < "$repo/patches/toolhive-v$version.patch"
owner_hash=$(printf '%s' "$repo" | sha256sum | cut -c1-16)
state_dir=${YLAN_MCP_STATE_DIR:-"$HOME/.local/state/ylan-mcp/$owner_hash"}
mkdir -p -m 0700 "$state_dir/bin"
(
    cd "$work/source"
    export GOTOOLCHAIN=local CGO_ENABLED=0 GOMAXPROCS=6 GOCACHE="$work/cache" GOMODCACHE="$work/modules"
    export GOPROXY=https://proxy.golang.org GOSUMDB=sum.golang.org
    "$work/go/bin/go" build -p 6 -trimpath -tags=netgo \
        -ldflags "-s -w -X github.com/stacklok/toolhive/pkg/versions.Version=v${version}-ylan.1 -X github.com/stacklok/toolhive/pkg/versions.Commit=$commit" \
        -o "$work/thv" ./cmd/thv
)
install -m 0755 "$work/thv" "$state_dir/bin/thv.new"
mv -f "$state_dir/bin/thv.new" "$state_dir/bin/thv"
TOOLHIVE_SKIP_UPDATE_CHECK=true TOOLHIVE_USAGE_METRICS_ENABLED=false "$state_dir/bin/thv" version
