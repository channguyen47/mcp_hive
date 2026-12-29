# ylan-mcp

Single-host MCP workloads for YLAN, managed by ToolHive. YLAN connects to the individual loopback Streamable HTTP endpoints in [ports.md](ports.md) and uses the reviewed tool profiles in [ylan/](ylan/). Installing clients, images, servers and toolchains is handled here. Each workload is described by one `servers/<name>/server.yaml` manifest.

## Quick start

Requires Ubuntu 24.04 or WSL2 Ubuntu, Docker Engine 28+ (29.9.2 was used for validation), Python 3.11+, curl, tar, patch and SHA-256 tools. Use a dedicated non-root account with Docker access. The installer builds the reviewed patch to ToolHive v0.81.0. See the [assessment](docs/assessment.md) for the resource, helper image and protocol differences that required it.

```sh
ss -ltnp
bin/install-toolhive.sh
bin/build-images.sh
```

The repository pins the built images by their immutable local image IDs. To deploy the exact reviewed images to another host, export the image bundles with `docker save` and transfer them through your approved artifact storage. Load the same bundles using `docker load`; `mcpctl apply` checks each ID before the container can start. An intentionally rebuilt image has a new ID. During development, review the new digests and record them in the manifests with `bin/mcpctl lock-images`. Review the resulting changes before production deployment. See [upgrading](docs/upgrading.md).

```sh
bin/mcpctl validate
bin/mcpctl apply
bin/mcpctl verify
bin/mcpctl status
bin/mcpctl logs serena_python
bin/mcpctl snippet serena_python
bin/mcpctl token serena_python    # the token YLAN sends, as NAME=value
bin/mcpctl diff serena_dev        # what the agent changed since its project was copied in
bin/mcpctl reset serena_dev       # start again from the source; the earlier copy is kept
bin/mcpctl remove serena_python   # stop it and delete its containers; its files stay
```

The optional server argument restricts a lifecycle command to that server. A server that fails does not stop the others from being applied; its output is kept under `failed/` in the state directory. `apply` is idempotent, recreates a workload when its reviewed manifest changes, and checks the effective runtime configuration before returning. `stop` stops selected workloads; the workspace copies remain available. `generate` regenerates the port table and YAML snippets.

The private ToolHive binaries/configuration/state are stored on the Linux filesystem under `~/.local/state/ylan-mcp/<repository-hash>`. Set `YLAN_MCP_STATE_DIR` to choose another private Linux filesystem directory. Use the same account and path for all lifecycle commands. Containers mount only `samples/` and the project copies. A manifest's `workspace/...` paths are under the state directory too, because a Windows drive is slow and does not keep symbolic links; `YLAN_MCP_WORKSPACE_DIR` chooses another place. WSL DrvFS does not reliably support the hardlink-based state file publication used by ToolHive. The helper proxy's configuration is passed through its command line, avoiding a filesystem bind mount.

On WSL, `mcpctl` and `build-images.sh` create and select an empty repository-local Docker configuration when `DOCKER_CONFIG` is unset, avoiding Docker Desktop credential helpers. Use `docker info` to confirm the Engine is available.

## YLAN contract

Paste the generated YAML blocks under `mcp.servers` in YLAN's `framework.yaml`. Each endpoint uses `http://127.0.0.1:<port>/mcp` and supports MCP initialize, tools/list and tools/call. Names and ports are stable. The proxy serves the initialize-based 2025-11-25 protocol needed by the client contract, preserving a single stateful stdio backend per project. No API port is published from the MCP containers. Every endpoint requires a token of its own: ToolHive checks a signed JWT whose audience is the server's name. `bin/mcpctl token <server>` prints the variable that the generated snippet's header names; put it in YLAN's `.env` or secrets. A token lasts 30 days. In its last 7 days, the next `mcpctl apply`, `verify` or `token` makes a new one and says so: give it to YLAN and restart YLAN before the old one ends. If a token may have leaked, delete `auth/key.pem` in the state directory and run `mcpctl apply`: every server restarts and all earlier tokens stop working. The signing key and tokens are in `auth/` in the state directory, readable only by its owner. The public key is served to ToolHive by the `ylan-mcp-keys` container on 127.0.0.1:9119, which must stay up.

YLAN enforces its reviewed catalogue and role permissions. Server-side tool filters use the same tool set. The Serena containers run as `20001:20001`, an account the host does not have, so that a process that escaped one would have no rights to your files. Their workspace folders belong to that UID: you can read them, but not change them, from the host. Edits and shell execution are marked `effect: compute`. Keep the YLAN catalogue in sync with this repo after any upgrade.

## Documentation

- [Phase 0 assessment and design](docs/assessment.md)
- [Adding a server](docs/adding-a-server.md)
- [Upgrading](docs/upgrading.md)
- [Development server runbook](docs/servers/serena_dev.md): C#, React/TypeScript, Flutter, Python and SQL Server
- [Serena runbook](docs/servers/serena.md)
- [Validation and measurements](docs/validation.md)

Only use these sample projects until a separately reviewed production workspace plan is approved. The build variant deliberately uses disposable copies and can execute code within the container.
