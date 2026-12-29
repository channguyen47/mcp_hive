# Serena runbook

## Workloads

| Workload | Project | Capability |
| --- | --- | --- |
| `serena_python` | `samples/python` | Read-only mount, ten read tools, no network |
| `serena_dotnet` | `workspace/serena_dotnet/project` | Independent writable .NET analysis copy, read tools only, no network |
| `serena_build_dotnet` | `workspace/serena_build_dotnet/project` | Independent writable .NET build copy, read/edit/shell tools, allow-listed proxy |

Roslyn's design-time build writes `obj/` and may execute project code. Its input is always a dedicated sample copy, and the read variant has logical read-only context and network isolation. The original sample is excluded from the C# containers. Each Serena process has a separate `SERENA_HOME` and a trusted external project configuration generated before project activation. The contexts force the tools interface and disable project switching. Dashboard and GUI logging are disabled.

The image pins Serena 2.1.0, Pyright 1.1.403, exact Roslyn version and Dart SDK 3.7.1 via upstream SHA-256 checks. Python dependencies use hash-locked requirements, including build-time dependencies. The .NET 10 SDK base is pinned by image digest. NuGet manifests pin exact direct versions and lock transitive versions/content hashes. The .NET image prepares the sample package cache and language server dependencies during image build. Set `PROJECT_RESTORE_TARGET` in a new C# manifest to the project-relative solution or project file. The analysis variant restores from the image cache, and the build variant can restore additional locked packages through the registry allowlist. Flutter, React/TypeScript and SQL Server are in the [development server](serena_dev.md).

## Start and test

```sh
bin/mcpctl apply serena_python
bin/mcpctl apply serena_dotnet
bin/mcpctl apply serena_build_dotnet
bin/mcpctl verify
bin/mcpctl status
```

Use a separate Python SDK environment for the tests. SDK 2.4 and Serena's SDK 2.2 dependencies must remain separate.

```sh
python3 -m venv tests/.venv
tests/.venv/bin/pip install --require-hashes -r tests/requirements.lock
tests/.venv/bin/python tests/smoke.py reference serena_python serena_dotnet serena_build_dotnet reconnect
tests/.venv/bin/python tests/security.py
```

The build test retrieves the original symbol body, builds, observes the deliberately failing discount test, edits `DiscountPrice.Total`, rebuilds, runs tests and runs the console app entirely in the container. It works on the disposable copy. Build commands may use the package registries in the profile. The .NET read variant uses an offline restored sample and cannot use the shell tool.

Review [validation and measurements](../validation.md). For ongoing usage, sample `docker stats --no-stream` for the servers and helpers, and record first semantic call latency. Increase limits only after measuring available memory on the shared host. Docker's memory figures include the workload's child language-server processes. Measure the host ToolHive proxy separately if needed.

## Troubleshooting

- **401 Unauthorized.** The client sends no token, or another server's. Compare with `bin/mcpctl token <server>`. A token lasts 30 days: when it is renewed, copy the new one to YLAN and restart YLAN. If a correct token is refused, check that `ylan-mcp-keys` runs, then `bin/mcpctl apply`.
- **A server does not start.** `mcpctl` names the file under `failed/` in the state directory that holds its output.
- **Docker credential helper fails in WSL.** Use the empty `DOCKER_CONFIG` created by the repository scripts. Verify it contains only `{}` as `config.json`.
- **Port already in use.** Check `ss -ltnp`. Choose a free port in the manifest only if the YLAN endpoint change is intentional, then regenerate the table/snippet and update YLAN.
- **ToolHive state publication error.** Keep `YLAN_MCP_STATE_DIR` on the Linux filesystem instead of a Windows drive. The default path is private and persistent for the invoking user.
- **Tool list is empty or mismatched.** Check the named tools in the context, review mode/project overrides and the manifest filter. The CLI takes repeated `--tools` flags. A single comma-containing flag is interpreted as one tool by this version.
- **MCP initialize error referring to the 2026 protocol.** Use the patched ToolHive build and restart the affected workload via `mcpctl stop` then `apply`. Its stdio proxy refuses modern stateless discovery before reaching the shared backend, preserving the legacy initialize-based client contract.
- **No symbols or references.** Look at `bin/mcpctl logs <server>`, including the proxy output. Confirm the project path, startup language, offline server cache, and .NET dependencies. First indexing can take longer than subsequent calls. Pyright 1.1.403 returns an unhandled-method error for `find_implementations`. Use `find_referencing_symbols` to find subclasses in Python. The C# variant uses Roslyn implementation queries.
- **NuGet or PyPI unreachable.** Verify the requested hostname against the manifest and test the Envoy logs with `docker logs <server>-egress`. Docker raw sockets are intentionally confined. Review any change to allowed hosts before applying.
- **MCP endpoint stops after restart.** Use `apply` to recreate the proxy as required. `thv restart` is a resume alias. The production systemd service uses `apply` and rechecks the actual endpoints at boot.
