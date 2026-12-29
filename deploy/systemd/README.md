# Boot integration

Use a dedicated non-root service account that can access the Docker runtime and is used for nothing else. The Serena images run as `20001:20001`; make sure no account or group on the host has that ID (`getent passwd 20001; getent group 20001`). `mcpctl` gives the workspace folders to that UID itself. To use another ID, change it in both Serena Dockerfiles and the manifests, then rebuild: the images' tool folders belong to it. Store the private Linux ToolHive state under that account's home or set `YLAN_MCP_STATE_DIR` consistently in the unit and manual lifecycle commands.

Install the patched ToolHive and load the reviewed images using the service account before installing this unit. Replace `User`, `Group`, `WorkingDirectory`, and the `ExecStart`/`ExecStop` paths with the actual deployment values. The service requires Docker, runs the same idempotent manifest application and stops these workloads when the service stops. It does not start or modify the YLAN API, GPU engine, or PostgreSQL.

With administrator authorization on the production host:

```sh
sudo install -m 0644 deploy/systemd/ylan-mcp*.service deploy/systemd/ylan-mcp-check.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ylan-mcp.service ylan-mcp-check.timer
sudo systemctl status ylan-mcp.service
ss -ltnp
```

`ylan-mcp-check.timer` runs `mcpctl apply` again every five minutes: it leaves healthy workloads alone and starts those whose proxy or container has died. ToolHive's proxies are host processes, which neither Docker nor ToolHive brings back.

Reboot test on a test host first and verify all endpoints and reconnect behavior after boot. The unit is supplied for review; it has not been installed on this development or production host.
