# Development server

`serena_dev` (port 9124) gives an agent one project and everything to develop it with: C# (.NET 10), React and TypeScript (Node 24), Flutter/Dart, Python 3.13, a headless Chromium for Playwright, and a SQL Server 2022 of its own. The project is a copy; nothing the agent does reaches the original.

| Profile | Tools | For |
| --- | --- | --- |
| `read` | symbols, references, search, list, read | investigators |
| `edit` | replace a symbol or text, create a file | roles that change code |
| `build` | `execute_shell_command` | roles that build, test and run it |

## What the agent uses in the shell

| Command | Does |
| --- | --- |
| `check [folder]` | builds and tests every project found; one line for each that passes, the end of the output of each that fails |
| `serve start <name> --port N -- <command>` | runs a server in the background and waits until it listens; also `logs`, `stop`, `list` |
| `db migrate`, `db reset`, `db query "<sql>"`, `db status` | the project's SQL Server; migrations are `db/migrations/*.sql`, made-up data is `db/seed.sql` |
| `git` | the project is a repository whose starting point is tagged `baseline` |

A command is stopped after 4 minutes with everything it started. Programs find the database in `DEV_DB_CONNECTION`, at 127.0.0.1:1433.

## Use it

```sh
bin/mcpctl apply serena_dev
bin/mcpctl token serena_dev       # for YLAN's .env
bin/mcpctl diff serena_dev        # review what the agent did
bin/mcpctl reset serena_dev       # new copy of the source; the earlier one goes to archive/
tests/.venv/bin/python tests/dev.py
```

In YLAN: paste [ylan/serena_dev.yaml](../../ylan/serena_dev.yaml) under `mcp.servers`, run `ylan mcp discover serena_dev --save`, and grant the profiles to a role.

**Another project:** put it under `samples/`, change `copies[0].source` in `servers/serena_dev/server.yaml`, then `reset`. `.git`, `node_modules` and virtual environments are not copied. Keep in `PROJECT_LANGUAGE` only the languages it uses (`csharp`, `typescript`, `dart`, `python`), to save memory. For an empty project, use a folder that holds only the specification. That works in all four languages without a restart, but the first call then takes 30 to 60 s, while the language servers look for code. TypeScript references need a `tsconfig.json`.

## Know before using it

- **The database starts empty each time the workload is started again.** `check` runs the migrations; `db reset` also loads the seed data. Never put real data in it.
- **Licence.** Starting it accepts Microsoft's licence for SQL Server Developer edition (`ACCEPT_EULA=Y`), which does not allow production use.
- **No Android, iOS or desktop builds:** Flutter runs its tests and builds for the web.
- **Nothing is published.** No port of a running application is reachable from the host, and there is no release step yet: take the result from the project folder. It belongs to the container's UID (20001), so copy files out of it rather than changing them there. Do not run git, npm or a build in it on the host: what the agent left there would run as you. Copies under `archive/` belong to your account.
- **Risk.** The agent can run any command in its container and reach the package registries in `profile.json`, which could also carry data out. Give it only code that may leave the machine.
- **Memory.** Limits add up to about 9 GiB with the database and helpers; about 1.7 GiB was in use after the tests.
