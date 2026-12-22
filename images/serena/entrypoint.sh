#!/bin/sh
set -eu
# Copy the reviewed config each start. Keep metadata and language server files
# out of the project and populate the external project dir before creation.
cp /etc/serena/serena_config.yml "$SERENA_HOME/serena_config.yml"
mkdir -p "$SERENA_HOME/projects/project"
if [ "$PROJECT_LANGUAGE" = csharp ]; then
    # Copy only the required Roslyn files, not the unused Dart SDK. Publish
    # the cache atomically so interrupted initialization can retry safely.
    cache="$SERENA_HOME/language_servers/static"
    mkdir -p "$cache"
    if [ ! -d "$cache/CSharpLanguageServer" ]; then
        tmp=$(mktemp -d "$cache/.roslyn-XXXXXX")
        cp -R /opt/serena-dependencies/language_servers/static/CSharpLanguageServer "$tmp/"
        mv "$tmp/CSharpLanguageServer" "$cache/"
        rmdir "$tmp"
    fi
fi
if [ ! -f "$SERENA_HOME/projects/project/project.yml" ]; then
    serena project create /project --name "$PROJECT_NAME" --language "$PROJECT_LANGUAGE" >&2
fi
# Pin the security-sensitive settings in the external project configuration.
python - <<'PY'
import os
from pathlib import Path
import yaml
path = Path(os.environ['SERENA_HOME']) / 'projects/project/project.yml'
config = yaml.safe_load(path.read_text())
path.with_name('project.local.yml').unlink(missing_ok=True)
config.update(agent_interface='tools', read_only=os.environ['PROJECT_READ_ONLY'] == 'true',
              language_servers=[os.environ['PROJECT_LANGUAGE']], activation_command=None,
              fixed_tools=[], included_optional_tools=[], excluded_tools=[],
              default_modes=[], added_modes=[], ls_specific_settings={},
              ls_additional_workspace_folders=[], ls_workspace_folders=['.'])
path.write_text(yaml.safe_dump(config, sort_keys=False))
PY
if [ "$PROJECT_LANGUAGE" = csharp ]; then
    # Restore the manifest's project/solution inside the dedicated copy. The
    # analyzer is offline; the build variant may restore missing packages via
    # its reviewed registry allowlist.
    target="/project/${PROJECT_RESTORE_TARGET:?set PROJECT_RESTORE_TARGET}"
    case "$(realpath -- "$target")" in
      /project/*) ;;
      *) echo "restore target must be inside /project" >&2; exit 1 ;;
    esac
    if [ "$PROJECT_READ_ONLY" = true ]; then
        dotnet restore "$target" --locked-mode --ignore-failed-sources --source /opt/nuget >&2
    else
        dotnet restore "$target" --locked-mode >&2
    fi
fi
exec serena start-mcp-server --project /project --context "$1" --transport stdio \
    --agent-interface tools --enable-web-dashboard false --open-web-dashboard false \
    --enable-gui-log-window false --tool-timeout "$2"
