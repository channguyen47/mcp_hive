#!/usr/bin/env python3
"""Offline manifest validation regressions, using only temporary repository copies."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent


def main():
    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp)
        (repo / 'bin').mkdir()
        shutil.copy(ROOT / 'bin/mcpctl', repo / 'bin/mcpctl')
        for folder in ('servers', 'samples', 'patches'):
            shutil.copytree(ROOT / folder, repo / folder)
        (repo / 'workspace').mkdir()
        python_manifest = repo / 'servers/serena_python/server.yaml'
        original = json.loads(python_manifest.read_text())
        build_profile = repo / 'servers/serena_build_dotnet/profile.json'
        original_profile = json.loads(build_profile.read_text())

        def validate():
            return subprocess.run(['python3', str(repo / 'bin/mcpctl'), 'validate'], text=True, capture_output=True)

        assert validate().returncode == 0, validate().stderr
        for label, mutate in (
            ('literal API key', lambda data: data['environment'].update(API_KEY='abcdef')),
            ('host credential mount', lambda data: data['mounts'][0].update(source='/home/user/.ssh')),
            ('duplicate port', lambda data: data.update(port=9120)),
            ('non-loopback bind', lambda data: data.update(host='0.0.0.0')),
            ('root container', lambda data: data['resources'].update(user='0:0')),
            ('unofficial database', lambda data: data.update(database={'name': 'X', 'image': {**data['image']}, 'resources': data['resources']})),
            ('unknown YLAN option', lambda data: data.update(ylan={'descriptions': {'no_such_tool': 'x'}})),
            ('unpinned image', lambda data: data['image'].update(id=None)),
        ):
            data = json.loads(json.dumps(original))
            mutate(data)
            python_manifest.write_text(json.dumps(data))
            assert validate().returncode != 0, f'{label} accepted'
            print(f'{label}: rejected')
        python_manifest.write_text(json.dumps(original))
        original_profile['network']['outbound']['insecure_allow_all'] = True
        build_profile.write_text(json.dumps(original_profile))
        assert validate().returncode != 0, 'unrestricted egress accepted'
        print('unrestricted egress: rejected')


if __name__ == '__main__':
    main()
