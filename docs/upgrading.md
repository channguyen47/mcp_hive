# Upgrading a workload

1. Review upstream release notes and security changes. Update explicit pins on the image base, Python lockfiles, language servers and any NuGet dependencies. Recheck transport, tool set, non-root compatibility, profiles and resource behavior. For a ToolHive upgrade, rebase the reviewed patch on a checksum-verified official release, repeat the Phase 0 assessment and retest the patch's container policy and protocol guard.
2. Build in development using `bin/build-images.sh`. Inspect the new image identities and review the source/lockfile changes. For locally built images, `bin/mcpctl lock-images <server>` updates the manifest to the image ID currently installed. Review each manifest using the changed image. A new image is deliberately an upgrade even when its local version tag is unchanged.
3. Apply only in the sample environment, then run `bin/mcpctl verify`, `tests/smoke.py`, and `tests/security.py` as described in the runbook. The controller retains an existing project copy. `bin/mcpctl reset <server>` replaces it from the source and keeps the earlier copy under `archive/`. A change to `bin/mcpctl` itself also counts as a new revision, so every workload is started again on the next apply and `verify` fails until then. Keep old reviewed image bundles available for rollback.
4. Review the new tool list and schemas. `bin/mcpctl generate` renders the reviewed YAML profiles and ports. Install the new reviewed images on the production host, verify their IDs, and run `bin/mcpctl apply <server>`.
5. **Re-review in YLAN.** On YLAN's own host/configuration, the administrator runs `ylan mcp discover <server> --save`, reviews the catalogue diff and approves the new input schemas. Update the generated YLAN snippet when tools, profiles or timeout settings change.
6. Confirm resource utilization, loopback bind, expected egress and reconnect. For rollback, restore the previous manifest and its reviewed image bundle, rerun `apply`, and re-review the catalogue in YLAN if needed.

## Image bundles

Save a bundle from the reviewed build host (including the locally built DNS helper). Pull the official Envoy helper using its pinned registry digest on deployment hosts. Transfer it through approved internal artifact storage and verify its SHA-256 before loading. Docker may assign new local image IDs after a rebuild, so do not silently rewrite manifests as part of routine apply.

```sh
docker save -o ylan-mcp-images.tar \
  ylan-mcp/reference:2026.12.18 ylan-mcp/serena-python:2.1.0 \
  ylan-mcp/serena-dotnet:2.1.0 ylan-mcp/dev:1 ylan-mcp/dns:1
sha256sum ylan-mcp-images.tar
# On deployment host after verifying the reviewed hash:
docker load -i ylan-mcp-images.tar
docker pull envoyproxy/envoy:distroless-v1.39.1@sha256:eb2c01c13125d1629637cb4e4cce7207009fb7cc2c8027f9742758549d15b6f4
docker pull mcr.microsoft.com/mssql/server:2022-latest@sha256:aa8b3d8c1fcfbc2613c30c9f47df4cdb83cca7d1af3793809be23d9268dc8aff
bin/mcpctl validate
bin/mcpctl apply
```

`ylan-mcp/dev:1` is built on `ylan-mcp/serena-dotnet:2.1.0`: rebuild it after that one. Its other pins are in `images/dev/Dockerfile` and `images/dev/requirements.lock`. The sample's `@playwright/test` version must match the browser image's, and Serena's TypeScript version is the one its release pins.

Container limits and user IDs are applied before startup by the reviewed ToolHive patch. The patch deliberately limits the YLAN stdio proxy to the initialize-based protocol. Re-test the readiness check against the official SDK 2.4 before changing that behavior.
