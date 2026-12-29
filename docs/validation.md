# Validation report

Date: 2026-12-22. WSL2 Ubuntu development host, Docker Engine 29.9.2, ToolHive v0.81.0-ylan.1, Serena 2.1.0, .NET SDK/runtime 10.0 and official MCP Python SDK 2.4.0.

## Results to date

- Official ToolHive release and checksum manifest, source archive, Go toolchain, and Serena wheel SHA-256 checks succeeded. The patched binary compiled and ran. Local reference, Serena Python, Serena .NET and DNS images were built from pinned official bases; Envoy was pulled by its publisher digest. Python direct, transitive and build-time packages have SHA-256 lockfiles. NuGet restored the three sample projects and generated version/content-hash locks. The image build successfully downloaded and verified the pinned Roslyn and Dart archives. The local image IDs are recorded in the four server manifests.
- The reference time server initialized over `http://127.0.0.1:9120/mcp`, listed two tools and returned UTC time using the official SDK.
- Python Serena initialized, listed ten tools, found symbols and bodies, and found cross-file references and the two subclasses. Pyright 1.1.403 returned `Unhandled method textDocument/implementation (-32601)` for `find_implementations`. The test exercises and records that upstream limitation and locates the two subclasses through referencing symbols. A forbidden shell call was denied.
- C# Serena initialized, listed ten tools, navigated namespaces and symbols, returned the `DiscountPrice.Total` body, found `Order.cs` references and located both interface implementations using Roslyn. A forbidden shell call was denied.
- The .NET build variant initialized, listed eighteen tools, built the sample, ran its intentionally failing test, changed the method through `replace_symbol_body`, rebuilt and passed both xUnit tests. Running the console in the container printed `Discounted total: 900`.
- Isolation tests confirmed no host sentinel read, no raw TCP or unlisted HTTP egress, no external DNS from the build workload, allow-listed NuGet access, failed Python read-only mount write, LAN connection refusal on six non-loopback addresses, and mutual isolation of the two .NET project copies. The container verification checked the exact image IDs, user, CPU, RAM, swap and no-new-privileges policy and actual mounts.
- Static manifest regression checks reject literal API keys, credential mounts, duplicate ports, non-loopback binds, root containers, unpinned images and unrestricted egress.

## Initial observed resources

The cold first apply included provisioning Serena's separate writable metadata and copying only the Roslyn dependencies for C# workloads. Later applies reuse those metadata files. Startup is measured from `thv run` until the effective policy and MCP initialize readiness checks succeed; `check_tree` and initial project-copy provisioning before launch are outside that timing. Language-server initialization includes first indexing (as reported in Serena logs). Docker stats are sampled working-set memory, not a guaranteed peak. CPU percent uses 100% per logical core.

| Workload | Cold/initial endpoint apply | Language-server startup / index | Later endpoint apply |
| --- | ---: | ---: | ---: |
| Reference | 1.59 s | n/a | 1.65 s |
| Python read | 2.90 s | 0.397 s | 1.60 s |
| .NET read | 26.73 s | 9.246 s (project loading 4.721 s) | 3.40 s |
| .NET build | 29.45 s (initial application with an unhealthy DNS helper, subsequently corrected) | measured in final run below | 3.69 s |

During the first successful build/edit/test run, sampled peaks were 490.2 MiB RAM and 142.02% CPU for the .NET build workload, 15.89 MiB and 0.48% for Envoy, and 9.238 MiB and 0.01% for CoreDNS. Initial limits remain conservative pending production capacity review.

## Residual risks and follow-up

- Loopback is a network boundary, not an identity boundary, so each endpoint also requires its own token (added 2026-12-26). A token lasts 30 days (365 until 2026-12-29), and mcpctl makes a new one in its last 7 days, which must then be copied to YLAN. Until it expires, whoever can read the state directory or YLAN's environment can use it.
- The build variant can execute arbitrary code in its own container, change its disposable workspace and reach approved package registries. Allowed services can still be used as data-transfer destinations. Roslyn analysis can execute project code during design-time builds, even in the logical read variant. Use only dedicated reviewed copies.
- Docker access is privileged on the host. The patch must be reviewed and rebased when ToolHive changes. The selected Envoy backend uses a recently added dynamic forward proxy resolved-address restriction feature. Review its security/release notes and repeat network tests when upgrading. The policy applies individual limits before startup and daemon-created Docker network isolation must be supported on the actual runtime.
- The host ToolHive proxy processes are local and not Docker containers. Record their host resource usage as part of production capacity budgeting. Resource limits are per application/helper container, and the production GPU/PostgreSQL host has not been measured.
- The systemd unit is provided for boot reapplication. A host reboot and production LAN/port test remain pending on the actual deployment environment. No production ERP source or YLAN repository was accessed.
- Dart/Flutter is covered by the development server (see the end of this report). Consider optional vMCP for other clients using a distinct reviewed endpoint. YLAN continues to use the four independent endpoints and requires catalogue re-review after upgrades.

## Test output

All final-image SDK smoke tests, static manifest tests, security checks, reconnect test, `apply`, and `verify` exited zero. All workloads were left running on the development host. The read-only source remained untouched, and the disposable .NET build copy contains the fixed method.

### Final measurements

The following table gives the final successful apply timings (metadata already populated), first language-server startup/indexing logged on the same server start, the highest CPU/RAM reading sampled during the final SDK smoke calls, and the idle memory snapshot after the final reconnect/verification. The reference call completes faster than the Docker stats sampling interval. Its observed CPU was 0.00%. The host-process RSS is a final `ps` snapshot for the ToolHive proxy corresponding to each listener; CPU is the process-lifetime average.

| Workload | Apply to MCP-ready | Language-server startup, including index | Sampled smoke RAM | Sampled smoke CPU | Idle container RAM | Proxy RSS / CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `reference` | 1.58 s | n/a | 53.57 MiB | 0.00% | 53.53 MiB | 97.5 MiB / 0.1% |
| `serena_python` | 1.61 s | 0.337 s | 189.4 MiB | 11.95% | 188.2 MiB | 98.7 MiB / 0.0% |
| `serena_dotnet` | 3.03 s | 4.577 s (solution load 2.757 s) | 193.9 MiB | 60.30% | 202.5 MiB | 100.2 MiB / 0.0% |
| `serena_build_dotnet` | 3.87 s | 3.609 s (solution load 2.289 s) | 390.0 MiB | 138.45% | 246.8 MiB | 101.0 MiB / 0.0% |
| `serena_build_dotnet-dns` | Included in build apply | n/a | 9.586 MiB | 0.02% | 9.363 MiB | n/a |
| `serena_build_dotnet-egress` | Included in build apply | n/a | 16.12 MiB | 0.59% | 16.41 MiB | n/a |

Smoke RAM and idle RAM are separate sampling windows; neither represents a guaranteed maximum under production load. The earlier cold build test had 490.2 MiB and 142.02% as higher observed samples. Container limits were still enforced throughout each test. `docker stats` reports the working set for each entire container, which includes the child language-server processes.

### Final SDK output (selected lines)

```text
reference: initialized mcp-time (2025-11-25); 2 tools
  get_current_time ... timezone UTC
serena_python: initialized Serena (2025-11-25); 10 tools
  get_symbols_overview ... PriceRule, StandardPrice, DiscountPrice
  find_symbol ... DiscountPrice/total ... return price * 9 // 10
  find_referencing_symbols ... sample_pkg/orders.py
  find_implementations: Pyright 1.1.403 does not implement this request (documented limitation)
  find_referencing_symbols ... StandardPrice, DiscountPrice
serena_python: forbidden shell tool denied (MCPError)
serena_dotnet: initialized Serena (2025-11-25); 10 tools
  get_symbols_overview ... Sample.Core/IPriceRule, StandardPrice, DiscountPrice
  find_symbol ... Sample.Core/DiscountPrice/Total
  find_referencing_symbols ... Sample.Core/Order.cs
  find_implementations ... Sample.Core/StandardPrice, Sample.Core/DiscountPrice
serena_dotnet: forbidden shell tool denied (MCPError)
serena_build_dotnet: initialized Serena (2025-11-25); 18 tools
  dotnet build --no-restore: Build succeeded (return_code=0)
  dotnet test --no-restore: Failed Sample.Tests.PricingTests.DiscountTotal
  Expected: 900, Actual: 1000 (return_code=1)
  replace_symbol_body: OK
  dotnet build --no-restore: Build succeeded (return_code=0)
  dotnet test --no-restore: Passed! Failed: 0, Passed: 2 (return_code=0)
  dotnet run --project Sample.App --no-restore: Discounted total: 900 (return_code=0)
```

### Final security output

```text
reference: verified
reference: host file read denied
reference: raw TCP egress denied
reference: unlisted HTTP egress denied
reference: LAN connection refused on all 6 non-loopback addresses
serena_build_dotnet: verified
serena_build_dotnet: host file read denied
serena_build_dotnet: raw TCP egress denied
serena_build_dotnet: unlisted HTTP egress denied
serena_build_dotnet: external DNS denied
serena_build_dotnet: allow-listed api.nuget.org reachable
serena_build_dotnet: allow-listed globalcdn.nuget.org reachable
serena_build_dotnet: allow-listed pypi.org reachable
serena_build_dotnet: allow-listed files.pythonhosted.org reachable
serena_build_dotnet: LAN connection refused on all 6 non-loopback addresses
serena_dotnet: verified
serena_dotnet: host file read denied
serena_dotnet: raw TCP egress denied
serena_dotnet: unlisted HTTP egress denied
serena_dotnet: LAN connection refused on all 6 non-loopback addresses
serena_python: verified
serena_python: host file read denied
serena_python: raw TCP egress denied
serena_python: unlisted HTTP egress denied
serena_python: read-only mount write denied
serena_python: LAN connection refused on all 6 non-loopback addresses
serena_dotnet: peer workspace inaccessible
serena_build_dotnet: peer workspace inaccessible
```

Both helpers were inspected as user `65532:65532` with `no-new-privileges:true`. The DNS helper is attached only to the build workload's internal network. Envoy is attached to the build internal network and ToolHive's external bridge. CoreDNS's original binary has a file capability that conflicted with dropping all capabilities, so the final DNS image copies the publisher binary into a fresh inode without file capabilities and runs it as non-root. The running helper reports `CoreDNS-1.14.0` and listens on its private `.:53` socket.

### Reconnect and idempotence output

The held SDK session first made a successful call. The workload was stopped, the SDK reported its expected connection/termination error, the controller reapplied the same manifest, and a fresh SDK session initialized and called the time tool. Proxy logs showed the old stdio attach closing and a new detached proxy process starting. The old connection's shutdown warnings were expected for this test.

```text
Existing MCP transport interrupted: ['ConnectError']
reference: applied in 1.58s
reference: initialized mcp-time (2025-11-25); 2 tools in 0.01s
Reference reconnected successfully
reference: already applied
serena_build_dotnet: already applied
serena_dotnet: already applied
serena_python: already applied
reference: verified
serena_build_dotnet: verified
serena_dotnet: verified
serena_python: verified
```

`ss -ltnp` after reconnect and idempotence showed exactly the four ToolHive listeners on `127.0.0.1:9120`, `127.0.0.1:9121`, `127.0.0.1:9122`, `127.0.0.1:9123`. The application containers and helper containers publish no ports. A connection attempt to each endpoint on all six non-loopback addresses was refused.

### Repository review

The final patch applies cleanly to a fresh pinned-source checkout (`patch --dry-run`); the equivalent install/build commands were exercised directly. `bash -n`, `python3 -m py_compile`, `bin/mcpctl validate`, `tests/validate_manifests.py`, and `git diff --check` succeeded. The exact image digests and generated snippets are present in the working tree for review. The working tree contains the README, docs, installer/controller and image build scripts, ToolHive patch, Dockerfiles and lockfiles, four manifests and profiles, two sample projects, three validation scripts and their SDK lockfile, four YLAN snippets, generated port table, and the systemd service template. The private Linux runtime state and writable `workspace/` copies are excluded from Git. No commits or pushes were made. The initial repository commit remains `79f40c5`.

## Development server and tokens, 2026-12-26

On the same WSL2 host, after a reboot, with `tests/dev.py`, `tests/smoke.py`, `tests/security.py` and `tests/validate_manifests.py`: all passed.

| `serena_dev`, through MCP | Result |
| --- | --- |
| `check` of the whole sample (C#, React/TypeScript, Flutter, Python), packages cached | passed, 13.5 s |
| Symbols and references in all four languages | found; first reference query 2 to 5 s |
| Break a function, see its test fail, repair it | passed |
| API on SQL Server, browser test of the website, Python report, Flutter web build | passed, 25 to 29 s |
| Command past its time limit | killed with everything it started |
| Database | reachable inside the container only |
| Wrong token; tool the role does not hold (YLAN's hub, branch `ylan-mcp`) | refused |
| Project holding only a specification (image run on its own, no network) | code created in each language was found, with its references; first call 61 s |
| Container killed during use | `mcpctl apply` brought it back in 22 s with the project intact |

Startup took 17 to 30 s. Memory after the tests was about 0.9 to 1.0 GiB for the workload and 0.65 GiB for SQL Server. The tool schemas are about 3,000 tokens (characters / 4). Peak memory under an agent's load has not been measured.

After the reboot the containers came back and the ToolHive proxies did not; `mcpctl apply` restored them. One `apply serena_dotnet` did not finish within 100 s while a 10 GB image was being unpacked. Five later recoveries of that server succeeded, so disk load is the likely cause, but it is not proven. The systemd units have not been installed.

## Container UID and token life, 2026-12-29

The four Serena servers run as `20001:20001` instead of `1000:1000`, which was also the host account's UID, from rebuilt images. Tokens last 30 days instead of 365, and the signing key was replaced. `tests/dev.py`, `tests/smoke.py`, `tests/security.py` (which now checks that the container's UID and GID are not the host account's) and `tests/validate_manifests.py` all passed.

- Existing project copies were given to the new UID with their content and git history intact.
- A token signed with the earlier key, and one server's token on another server, were refused (401).
- `reset`, tried on a separate workspace folder, moved the earlier copy to `archive/` as the host account's own files and made a new copy for the container.
- Changing only the manifest's UID does not work: Flutter and the project's Python belong to the UID the image was built with.
- Renewal, tried with a simulated clock: a token is kept on day 22 and replaced on day 24.
