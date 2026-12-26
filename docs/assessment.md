# Phase 0 assessment

**Date:** 2026-12-22 (WSL2 development host)  
**Decision:** the owner approved the recommended create-time policy patch. The original Phase 0 findings below are retained, followed by implementation findings.

## Evidence and versions

- ToolHive **v0.81.0**, stable release published 2026-12-17. The downloaded Linux amd64 release reported commit `51210b7eb9c7682421f20e44aed7f76d38fbe3df`, Go 1.27.5. Earlier v0.64.0 was checked first, but the update notification identified v0.81.0 and the official release API confirmed it was stable.
- Downloaded `toolhive_0.81.0_linux_amd64.tar.gz` and its release checksum manifest into `/tmp/ylan-thv81/`. The archive hash was checked against the GitHub release asset digest and the checksum manifest. Both matched. The release also provides a Sigstore bundle and SBOM. The binary was extracted in `/tmp` for inspection. No system-wide installation was made.
- Inspected `thv --help`, `thv run --help`, `thv version`, `thv list --help`, `thv start --help`, `thv logs --help`, `thv group create --help`, and `thv vmcp serve --help` plus the v0.81.0 release source.
- Serena **serena-agent 2.1.0**, verified through PyPI metadata and the hash-checked wheel extracted in `/tmp/ylan-research/serena/`. Reviewed the code in that wheel. Serena has not yet been installed with its dependencies or run.
- WSL2 x86_64, Docker Engine 29.9.2 (client and server), API 1.56, Python 3.13.12. `ss -ltn` showed no listeners in 9100–9199 on this development host. The production Ubuntu host has not been examined. Repeat `ss -ltnp` there before starting workloads.

| Artifact | SHA-256 |
| --- | --- |
| ToolHive `toolhive_0.81.0_linux_amd64.tar.gz` | `1992a930a66dbea44bbe4c58a764ecaf35fb1f8c3d4c0a0576eebf0191c5a6ad` |
| ToolHive `toolhive_0.81.0_checksums.txt` | `f4150949443b9de6fe3f6aa6dd78f23012f7b29f49e7a439f0e185100052baa4` |
| Serena `serena_agent-2.1.0-py3-none-any.whl` | `cc6ae542c39b4de5d98cdf35a4ceb0b551f316c5f22e9d0f0b0c5f35d6b95d87` |

Sources: [ToolHive release](https://github.com/stacklok/toolhive/releases/tag/v0.81.0), [release API](https://api.github.com/repos/stacklok/toolhive/releases/tags/v0.81.0), [install documentation](https://docs.stacklok.com/toolhive/guides-cli/install), [Serena 2.1.0 on PyPI](https://pypi.org/project/serena-agent/2.1.0/).

## ToolHive findings

| Area | Verified behavior and design implications |
| --- | --- |
| Install | Official Linux release tarball and checksum file exist. Homebrew is also documented. Linux uses Docker or Podman. The eventual installer should pin the release and the archive SHA-256 directly, verify it before extraction and support a local install directory. |
| Proxy address | `--host` defaults to `127.0.0.1`. Set it explicitly along with `--proxy-port`. |
| Transport | `--transport` accepts `stdio`, `sse`, and `streamable-http`. `--proxy-mode streamable-http` is the default for stdio. `--target-port` and `--target-host` apply to HTTP/SSE upstreams. Use stdio and omit the target port and `--publish` for the planned workloads. |
| Endpoint | The source constant `HTTPStreamableHTTPEndpoint` is `mcp`. YLAN should connect to `http://127.0.0.1:<port>/mcp`. ToolHive handles HTTP and sessions, so Serena needs no network listener. The Host header and SDK session behavior still require a live smoke test. |
| Mounts | `--volume HOST:CONTAINER[:ro]` is repeatable. `--read-only-rootfs` exists in v0.81.0 and provides small noexec tmpfs mounts under `/tmp`, `/var/tmp` and `/run`. This is optional hardening and must be tested against language-server caching and build execution. |
| Environment and secrets | `--env KEY=VALUE` and `--secret NAME,target=ENV` are supported. Avoid `--env-file` for these workloads. Manifest secret fields should contain names/references and sensitive environment values must be rejected. |
| Profiles | `--permission-profile none`, `network`, or a JSON file. By default a registry workload takes its registry profile and a direct image gets the `network` profile. Always choose explicitly. |
| Network | `--isolate-network` defaults to true. ToolHive isolation only applies in bridge mode. `--network none` disables networking at the runtime level and may be useful for stdio servers that need no network. It must be tested. `--allow-docker-gateway` defaults to false and should stay false. |
| Naming and groups | `--name` and `--group` are present. ToolHive accepts explicit container image references, registry names, and `uvx://`, `npx://`, `go://` schemes. `--from-config` also accepts exported configurations. Use digest-qualified references to reviewed images, since registry entries and protocol-generated images may change. |
| Tool filtering | `--tools` accepts tool names and can enforce the same allowlist exposed to YLAN in addition to the Serena context. Verify filtering by listing and attempting a forbidden tool call. |
| Lifecycle | `thv list --all --format json` includes stopped workloads. `stop`, `start` (alias `restart`), `rm`, and `logs` are available. `restart` only starts a stopped workload, so a forced restart is stop then start. `thv logs NAME --proxy` reads proxy logs, while `thv logs NAME` reads container logs. |
| Reboot | The Docker workload and isolation containers use `unless-stopped`. The local ToolHive HTTP proxy is a host process and its restoration after reboot must be tested. Plan a systemd service under the same dedicated service account that reapplies the manifests and checks the HTTP endpoints. Docker container restart by itself does not establish that the proxy listener is healthy. |
| CPU and memory | **Blocking deviation.** Neither CLI help nor `RunConfig`/Docker container creation has a CPU or memory limit option. The Kubernetes operator does have resources, but Kubernetes is outside task scope. See the security decision below. |
| Authentication | The proxy supports OIDC/JWT using issuer, JWKS, audience and optional introspection flags. It supports Cedar authorization through `--authz-config`. No inbound shared static bearer-token validator was found in the CLI/source. `--remote-auth-bearer-token` authenticates ToolHive to an upstream remote server. Begin with anonymous loopback endpoints as the contract permits. |
| Telemetry | `--enable-audit`, `--audit-config` and OpenTelemetry flags are present. Keep OTLP disabled, metrics and traces disabled, avoid collecting tool arguments unless required, and use local logs. Set `TOOLHIVE_USAGE_METRICS_ENABLED=false` and `TOOLHIVE_SKIP_UPDATE_CHECK=true` in managed execution. These names are confirmed in `pkg/usagemetrics/collector.go` and `pkg/updates/client.go`. |
| vMCP | `thv group create GROUP` and `thv vmcp serve --group GROUP` are supported. Quick mode defaults to host `127.0.0.1`, port `4483`, with anonymous authentication. Assess for other clients later. YLAN retains separate endpoints and names. |

Official references: [ToolHive CLI quickstart](https://docs.stacklok.com/toolhive/guides-cli/quickstart), [file system access](https://docs.stacklok.com/toolhive/guides-cli/filesystem-access), [network isolation](https://docs.stacklok.com/toolhive/guides-ui/network-isolation), [architecture](https://docs.stacklok.com/toolhive/concepts/architecture), [observability](https://docs.stacklok.com/toolhive/concepts/observability), [pinned source and permission architecture](https://github.com/stacklok/toolhive/blob/v0.81.0/docs/arch/05-runconfig-and-permissions.md).

### Permission profile format

The release source documents top-level `read` and `write` lists, `network` and `privileged`. Each list entry is a mount declaration. Use empty arrays and explicit `--volume` declarations for application files, and keep privileged false. An outbound build profile would start with the following proposed hosts. Runtime restore tests must establish the actual minimal set.

```json
{
  "read": [],
  "write": [],
  "privileged": false,
  "network": {
    "outbound": {
      "insecure_allow_all": false,
      "allow_host": ["api.nuget.org", "globalcdn.nuget.org", "pypi.org", "files.pythonhosted.org"],
      "allow_port": [443]
    }
  }
}
```

The vendor documents leading-dot domain suffix rules. Prefer exact hostnames where possible. An empty outbound host/port list denies outbound HTTP proxy access. **Deviation:** `network.inbound.allow_host` is accepted for compatibility but ignored in v0.81.0. The source describes its replacement by proxy-specific controls. Do not rely on that field for host or LAN isolation. For stdio, no application port needs to enter the container.

## Security decision required before Phase 1

Several issues affect the explicit section 6 requirements even when all application manifests are correct.

1. **Limits from container creation.** `pkg/container/docker/client.go`, `createMcpContainer`, creates a Docker `HostConfig` with mounts, network, caps, security options, root filesystem and restart policy but no CPU or memory resource fields. DNS and egress auxiliary containers similarly lack limits. The [Docker-supported `docker update --cpus N --memory SIZE --memory-swap SIZE`](https://docs.docker.com/reference/cli/docker/container/update/) applies persistent resource limits to an existing container. With unmodified `thv run`, the server and helpers start before this command can run. There is a resource-exhaustion window and a partial-apply failure window. Post-start limiting alone is insufficient if the requirement holds throughout creation and startup. A dedicated, bounded runtime plus verified per-container updates could reduce that risk, but would be a different requirement from individual create-time limits.
2. **Image pinning and sources of isolation helpers.** `client.go` hardcodes `DnsImage = "dockurr/dnsmasq:latest"`. On the isolated bridge path, ToolHive starts this DNS container before creating the MCP server, with no supported override for the image. This is a third-party image, uses a mutable tag, and is built from an Alpine `edge` base. Its Dockerfile has no `USER` and its entrypoint starts as root before dnsmasq switches users. Both a root container start and the third-party source require explicit approval in section 9. The default Squid egress image is also `ghcr.io/stacklok/toolhive/egress-proxy:latest`, though it has an environment override. The Envoy backend (`TOOLHIVE_NETWORK_PROXY=envoy`) uses the publisher's pinned `envoyproxy/envoy:distroless-v1.39.1@sha256:eb2c01c13125d1629637cb4e4cce7207009fb7cc2c8027f9742758549d15b6f4` and addresses a documented DNS rebinding weakness in the Squid backend. Switching to Envoy still creates the hardcoded DNS sidecar.
3. **Privilege settings.** ToolHive leaves the MCP container's user to the image, drops all application-container capabilities by default, and passes `SecurityOpt: ["label:disable"]`. No CLI switch or permission field sets `no-new-privileges` in this release. Docker supports `--security-opt no-new-privileges` at create time and a daemon default `no-new-privileges`. Changing the shared daemon may affect unrelated workloads and is outside the present setup. Use numeric non-root image users and create-time security enforcement. Verify the sidecars too.
4. **Network verification.** ToolHive installs internal networks and a DNS proxy alongside the egress proxy. The allowlist controls outbound application HTTP traffic but a DNS sidecar may provide a DNS channel. Test DNS/raw TCP and peer-container reachability as well as HTTP. For reference and Python read workloads, Docker's `--network none` with stdio is a candidate for full network denial without auxiliary DNS or egress containers. The build workload still requires a compliant allow-listed egress implementation. No unrestricted egress trial is needed.

Evidence: [v0.81.0 Docker runtime source](https://github.com/stacklok/toolhive/blob/v0.81.0/pkg/container/docker/client.go), [Squid implementation](https://github.com/stacklok/toolhive/blob/v0.81.0/pkg/container/docker/squid.go), [Envoy implementation](https://github.com/stacklok/toolhive/blob/v0.81.0/pkg/container/docker/envoy.go), [DNS sidecar Dockerfile](https://github.com/dockur/dnsmasq/blob/master/Dockerfile), [Docker daemon defaults](https://docs.docker.com/reference/cli/dockerd/), [Docker run security options](https://docs.docker.com/reference/cli/docker/container/run/).

### Options for the repository owner

- **Recommended: keep the requirements strict.** Approve a small, maintained patch to the pinned official ToolHive source or an equivalent create-time Docker policy layer. It must enforce resource limits and no-new-privileges on all workload/helper containers, use a pinned official-base non-root DNS implementation, and preserve network isolation. Prefer the Envoy backend. The patch route replaces the prebuilt release executable with a reproducible build from the verified upstream source and reviewed patch. The local ToolHive MCP proxy remains the only HTTP transport layer. Validate the mechanism before any container launch.
- **Use the release binary with explicit exceptions.** Approve the bundled third-party DNS helper (including its root startup and mutable reference), ToolHive helper-generated mounts, and transient unbounded startup until Docker updates can be applied. This falls short of the strict pinning and container requirements and is a poor fit for the shared production host. Daemon-level no-new-privileges or other dedicated runtime isolation would also need a decision.
- **Defer allow-listed workloads pending upstream support.** This permits investigation of stdio over a fully disconnected container network, but creation-time limits still need an approved solution. It does not fulfill the .NET build requirement until resolved.

At the Phase 0 gate, no workload had been created. Section 3 calls for a stop when verification reveals a conflict with section 6. Section 9 requires authorization for root containers and third-party sources. Resolving these differences before using ToolHive avoids launching an out-of-policy isolation helper or unbounded container.

## Serena findings (2.1.0)

The pinned wheel metadata requires Python `>=3.11,<3.15` and pins `mcp==2.2.0` and `pydantic==2.12.5`, among other direct dependencies. The wheel has been verified at the SHA-256 above. Use a private virtual environment in each image and a complete transitive hash-locked requirements file. The MCP SDK 2.4 client used for validation is a separate environment from Serena's SDK 2.2 server.

The upstream Docker image is documented but has limitations. The design calls for local images built from digest-pinned official bases to control the non-root user, language server versions, dependency hashes and installed toolchains. A smaller Python image and a .NET SDK 10 image with Python are planned.

### Server and configuration

The wheel's `serena/cli.py` confirms the proposed server command and option types:

```sh
serena start-mcp-server --project /project --context /etc/serena/read.yml \
  --transport stdio --agent-interface tools --enable-web-dashboard false \
  --open-web-dashboard false --enable-gui-log-window false --tool-timeout 120
```

The `SERENA_HOME` environment variable controls the external data directory. The template sets the agent interface to REPL, and the underlying config class defaults to tools. The shipped template has an empty trust list, but the class defaults to trusting `**`. Pin both settings explicitly along with dashboard and GUI disablement. The `auth_secret` field is used in `project_server.py` for its own project server, so it does not provide authentication for the stdio MCP endpoint.

`project_serena_folder_location` supports `$projectDir` and `$projectFolderName`. The method `get_project_serena_folder` falls back to a repository-local `.serena` when the external folder is absent. Construct the trusted external project metadata folder **before** creating its project configuration. Calling `serena project create` without taking that step could reuse a repository-local configuration. The CLI supports `--name`, `--language` (alias `--ls`) and optional `--index`. Each workload needs independent metadata with project-specific `read_only`, explicit language server, no activation command, and the tools interface. The project source must never control that metadata. Check the config and tool list when applying a workload.

The context supports `fixed_tools` and `single_project`. The wheel's `ToolSet.apply` resets the tool list at a fixed definition, but `determine_base_toolset` processes modes and project config **after** the context, so later definitions can alter the set. Ensure reviewed modes and project configuration agree with the exact context, use ToolHive's `--tools` filter as well, and fail validation on tool-list drift. `single_project` applies once a project is active. Start with an explicit project path. Read contexts use the ten requested read tools. Build contexts also include the seven edit tools and the shell tool. All requested tool implementations are present in the wheel. Test the names and actual schemas under MCP; static class inspection is insufficient to prove the final set.

### Language server pins and preparation

| Language | Pin and source verification |
| --- | --- |
| Python | `solidlsp/language_servers/pyright_server.py` pins `1.1.403` and builds a `uvx` dependency provider. `solidlsp/dependency_provider.py` accepts `ls_path` for a preinstalled executable. Bake `pyright[nodejs]==1.1.403` into the locked image and set `PYRIGHT_PYTHON_IGNORE_WARNINGS=1`. Check the wheel and Node dependency at build time and validate offline startup. |
| C# | `solidlsp/language_servers/csharp_language_server.py` pins `roslyn-language-server.linux-x64` **5.5.0-2.26078.4**, SHA-256 `1aad25de456d637a1eee993ca0d569a1b78d711744ccb36410a3a20250a48aa6`. The package is downloaded from `www.nuget.org/api/v2/package/` and permits redirects to `nuget.org` and `globalcdn.nuget.org`. The extract path is `tools/net10.0/linux-x64`. Use .NET 10 SDK. |
| Dart | `solidlsp/language_servers/dart_language_server.py` pins SDK **3.7.1**, Linux x64 SHA-256 `2813959e7d9650334015b927cc533f5beadfbf7fa48248beec471f8942a0ee71`, from `storage.googleapis.com`. A Flutter-specific image can follow. |

The CLI has `serena download-ls-dependencies csharp dart`. Run at build time using fixed cache locations distinct from the per-workload writable metadata volume, so mounting `SERENA_HOME` cannot conceal the pre-downloaded files. Verify the paths and hashes in the built images. Roslyn's design-time build can execute project code and write intermediate files. For C# read access, keep the YLAN profile and context read-only and put the analyzer on its own writable disposable copy, with network denied and all dependencies restored ahead of time. The read-only requirement on the original source is satisfied by leaving it outside this container. Treat C# read as having a code execution risk even with no shell tool. The build variant uses a separate writable copy and isolated package-cache directories.

Sources: [Serena package](https://pypi.org/project/serena-agent/2.1.0/), [installation](https://oraios.github.io/serena/02-usage/010_installation.html), [running](https://oraios.github.io/serena/02-usage/020_running.html), [configuration](https://oraios.github.io/serena/02-usage/050_configuration.html), [security](https://oraios.github.io/serena/02-usage/070_security.html).

## Intended manifest design after the decision

One manifest per workload under `servers/<name>/server.yaml`, with JSON-compatible YAML to keep `mcpctl` standard-library-only. Include image digest, fixed loopback address/port, stdio transport and streamable proxy mode, exact CLI arguments, reviewed mounts, environment, secret references, resource limits, profile file and YLAN tool profiles. Validate names against `[a-z][a-z0-9_]{0,23}`, unique ports and volumes under verified sample/workspace directories. Disallow credentials, unexpected environment fields, literal secrets, sockets and path/symlink traversal. Keep ToolHive client registration disabled for unrelated clients.

Proposed development ports (free in the observed WSL2 listener snapshot, pending production check). Generate the definitive `ports.md` from manifests once the security decision is made.

| Proposed name | Port | Intended project | Initial limit estimate (proposal, unmeasured) |
| --- | --- | --- | --- |
| `reference` | 9120 | Official MCP reference server | 256 MiB / 0.5 CPU |
| `serena_python` | 9121 | Python sample, read-only | 1 GiB / 1 CPU |
| `serena_dotnet` | 9122 | .NET sample, independent analyzer copy | 2 GiB / 1 CPU |
| `serena_build_dotnet` | 9123 | .NET sample, independent writable copy | 4 GiB / 2 CPUs |

Budget helper/proxy resources separately. These limits are initial values for testing, subject to actual startup, indexing and build measurements and production headroom.

`mcpctl apply` will reconcile only its own workloads, detect a changed manifest, recover stopped or interrupted workloads, and verify the effective runtime state before reporting success. Other subcommands cover stop, status, logs, snippet and verify. YLAN snippets are generated from the manifest profiles and use `effect: compute` for edits and command execution. An upgrade requires YLAN catalogue re-review with `ylan mcp discover <server> --save`.

## Validation status

```text
toolhive_0.81.0_linux_amd64.tar.gz: OK
toolhive_0.81.0_checksums.txt: OK
ToolHive v0.81.0
Commit: 51210b7eb9c7682421f20e44aed7f76d38fbe3df
Platform: linux/amd64
serena.whl: OK
Docker Engine: 29.9.2
thv list --all --format json: []
WSL2 ss -ltn: no listeners in 9100–9199
```

The Phase 0 CLI and release-source checks completed before any MCP container was started. The owner then approved the patched implementation. See [validation](validation.md) for the subsequent runtime results and outstanding checks. The production host and ERP code were never accessed.

Once resolved, validate the trivial MCP reference server first, then Python read and C# analysis, then the build/edit/failing-test/fix/run path. Run the requested host/egress/write/peer isolation and reconnect checks against all instances. Measure resources per workload with the sidecars and host proxy accounted for. Test loopback-only listening on the development and production hosts. Future work includes a separate Flutter image, optional vMCP for other clients and proxy authentication compatible with YLAN's static-header contract.

## Approved implementation findings

The owner approved the patched-ToolHive option. `patches/toolhive-v0.81.0.patch` is applied to the official source archive (SHA-256 `5ef1cc90d7c2705d818b6c3203786c61a7b169c5fb87b6a22b587d88cf49fd77`). The verified official Go 1.27.5 toolchain builds `v0.81.0-ylan.1`; Go modules are checked using upstream `go.sum` and the public Go checksum database. The installer verifies the official release tarball before building the patched executable. The runnable artifact is installed atomically in private Linux-native state.

The creation policy fails closed without a per-container policy. It configures the immutable local image ID, non-root UID/GID, memory limit, equal memory-swap limit, CPU quota, all-capabilities drop and `no-new-privileges` before any create/reuse/start. It compares limits and runtime identity on reuse, and refuses to replace containers owned by another checkout. The manifest controller checks Docker's effective settings, mounts, networks, loopback listener and an MCP readiness probe.

Disconnected stdio workloads use Docker `network: none` with the `none` permission profile. ToolHive's proxy still runs on the host and communicates through stdio. On the bridge path, the patched DNS helper is built from the official pinned CoreDNS image. It runs as a non-root user with its own bounded resources and refuses non-local DNS requests. It is attached only to the workload-internal network. The pinned official Envoy helper applies the HTTPS allowlist on the isolated bridge and gets its egress configuration via `--config-yaml`, avoiding a host file bind mount. The upstream Envoy backend skipped creating its egress container for stdio workloads, so the patch creates the egress-only proxy during `SetupEgress` before the application container starts.

During initial SDK testing, ToolHive's Go readiness client negotiated the stateless 2026-07-28 protocol first. The shared stdio backend then rejected YLAN's legacy initialize request. The patch returns an unsupported-protocol response with 2025-11-25 as the supported revision for Modern requests to the stdio HTTP proxy. This leaves official SDK clients free to negotiate down without locking the shared backend into the modern protocol. Python SDK 2.4 initialize, list and call subsequently worked. The CLI `--tools` flag also requires one occurrence per tool (a comma-separated value is treated as one literal name), despite its help text. `mcpctl` emits repeated flags.

Serena's minimal config requires a `projects` key and custom contexts require a `prompt` field. The pinned Pyright 1.1.403 implements symbol overview, symbol retrieval and references, but returns `-32601` for `textDocument/implementation`. The smoke test exercises that request and verifies the implementations through references. C# Roslyn is tested independently. The .NET analysis/build images contain verified Roslyn and Dart dependencies, plus the hash-locked Python environment and NuGet package cache. The separate Dart SDK is prepared at build time but kept out of the per-project C# metadata copy.

ToolHive's state file writer uses hardlinks and failed on WSL DrvFS. The installer and controller use a common private Linux state path instead. This path holds the binary, configuration and lifecycle state. It is excluded from container mounts. Container source and writable metadata directories remain in the repository.

## Development server design (2026-12-26)

- **Purpose.** Find out whether YLAN's local models can build, refactor and test an application end to end through MCP. One workload, `serena_dev`, holds one project and four stacks.
- **Tiers are YLAN profiles** (`read`, `edit`, `build`) on that one server, so that all three see the same files. Separating `edit` from `build` limits what a role is offered; it is not a security boundary, since an edited project file can run code when it is built. The container is the boundary.
- **Tokens.** ToolHive has no static-token check, but it validates JWTs. `mcpctl` signs one per server (RS256, audience = the server's name), and the pinned Envoy image serves the public key on loopback.
- **Database.** ToolHive does not join containers to its own, so `mcpctl` starts SQL Server itself, in the workload's network namespace. It has the same hardening, plus `NET_BIND_SERVICE`, without which the kernel refuses to run `sqlservr` (it carries that file capability). Nothing is published to the host.
- **Own code in the image:** `check`, `serve` and `db`, one-word commands for what a small model otherwise gets wrong, and a replacement for Serena's `util/shell.py`, which has no time limit and leaves processes running. The build checks the hash of the file it replaces.
