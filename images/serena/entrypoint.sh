#!/bin/sh
set -eu
# Copy the reviewed config each start. Keep metadata and language server files
# out of the project and populate the external project dir before creation.
cp /etc/serena/serena_config.yml "$SERENA_HOME/serena_config.yml"
mkdir -p "$SERENA_HOME/projects/project"
baked=/opt/serena-dependencies/language_servers/static
servers="$SERENA_HOME/language_servers/static"
mkdir -p "$servers"
if [ -d "$baked" ]; then
    for source in "$baked"/*; do
        name=${source##*/}
        if [ -O "$source" ]; then
            # This user's own files in the image: use them in place.
            [ -L "$servers/$name" ] || rm -rf "${servers:?}/$name"
            ln -sfn "$source" "$servers/$name"
        elif [ ! -d "$servers/$name" ]; then
            # Publish the copy atomically so interrupted initialization can retry safely.
            tmp=$(mktemp -d "$servers/.copy-XXXXXX")
            cp -R "$source" "$tmp/"
            mv "$tmp/$name" "$servers/"
            rmdir "$tmp"
        fi
    done
fi
if [ ! -f "$SERENA_HOME/projects/project/project.yml" ]; then
    serena project create /project --name "$PROJECT_NAME" --language "${PROJECT_LANGUAGE%%,*}" >&2
fi
# Pin the security-sensitive settings in the external project configuration.
/opt/serena/bin/python - <<'PY'
import os
from pathlib import Path
import yaml
path = Path(os.environ['SERENA_HOME']) / 'projects/project/project.yml'
config = yaml.safe_load(path.read_text())
path.with_name('project.local.yml').unlink(missing_ok=True)
config.update(agent_interface='tools', read_only=os.environ['PROJECT_READ_ONLY'] == 'true',
              language_servers=os.environ['PROJECT_LANGUAGE'].split(','), activation_command=None,
              fixed_tools=[], included_optional_tools=[], excluded_tools=[],
              default_modes=[], added_modes=[], ls_specific_settings={},
              ls_additional_workspace_folders=[], ls_workspace_folders=['.'])
path.write_text(yaml.safe_dump(config, sort_keys=False))
PY
if [ "$PROJECT_READ_ONLY" = false ] && command -v git >/dev/null && [ ! -e /project/.git ]; then
    # The starting point `mcpctl diff` compares with.
    git config --global --replace-all safe.directory /project
    git config --global user.name agent
    git config --global user.email agent@localhost
    git config --global init.defaultBranch main
    (cd /project && git init -q && git add --all && git commit -q --allow-empty -m 'Starting point' && git tag baseline)
fi
if [ -n "${PROJECT_RESTORE_TARGET:-}" ]; then
    # Restore the manifest's project/solution inside the dedicated copy. The
    # analyzer is offline; the build variant may restore missing packages via
    # its reviewed registry allowlist. A project the agent left broken must not
    # keep the server, its only way to repair it, from starting.
    target="/project/$PROJECT_RESTORE_TARGET"
    case "$(realpath -m -- "$target")" in
      /project/*) ;;
      *) echo "restore target must be inside /project" >&2; exit 1 ;;
    esac
    if [ "$PROJECT_READ_ONLY" = true ]; then
        dotnet restore "$target" --locked-mode --ignore-failed-sources --source /opt/nuget >&2 || failed=1
    else
        dotnet restore "$target" >&2 || failed=1
    fi
    [ -z "${failed:-}" ] || echo "WARNING: dotnet restore failed: C# symbols will be incomplete" >&2
fi
exec serena start-mcp-server --project /project --context "$1" --transport stdio \
    --agent-interface tools --enable-web-dashboard false --open-web-dashboard false \
    --enable-gui-log-window false --tool-timeout "$2"
