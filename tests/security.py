#!/usr/bin/env python3
"""Isolation checks on the running sample workloads. Requires Docker and ss."""
import argparse
from importlib.machinery import SourceFileLoader
import json
import os
from pathlib import Path
import socket
import subprocess

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = SourceFileLoader('mcpctl', str(ROOT / 'bin/mcpctl')).load_module().WORKSPACE


def run(args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def exec_python(name, code):
    subprocess.run(['docker', 'exec', name, 'python', '-c', code], check=True)


def denied(name, code, label):
    exec_python(name, code)
    print(f'{name}: {label} denied', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('server', nargs='*')
    args = parser.parse_args()
    manifests = {p.parent.name: json.loads(p.read_text()) for p in sorted((ROOT / 'servers').glob('*/server.yaml'))}
    targets = args.server or list(manifests)
    sentinel = WORKSPACE / '.host-private-marker'
    sentinel.write_text('host-only sample sentinel\n')
    created = [sentinel]
    try:
        addresses = [entry['local'] for iface in json.loads(run(['ip', '-j', 'address', 'show', 'scope', 'global'], capture_output=True).stdout)
                     for entry in iface.get('addr_info', []) if entry.get('local')]
        for name in targets:
            m = manifests[name]
            run([str(ROOT / 'bin/mcpctl'), 'verify', name])
            exec_python(name, f"import os; assert os.getuid() not in (0, {os.getuid()}) and os.getgid() != {os.getgid()}; "
                        "assert 'NoNewPrivs:\\t1' in open('/proc/self/status').read(); "
                        "assert not os.path.exists('/var/run/docker.sock')")
            denied(name, f"from pathlib import Path\ntry:\n Path({str(sentinel)!r}).read_text()\nexcept OSError:\n pass\nelse:\n raise AssertionError('host file readable')", 'host file read')
            denied(name, "import socket; s=socket.socket(); s.settimeout(4); assert s.connect_ex(('1.1.1.1',443)) != 0", 'raw TCP egress')
            denied(name, "import urllib.request\ntry:\n urllib.request.urlopen('https://example.com',timeout=5)\nexcept Exception:\n pass\nelse:\n raise AssertionError('unlisted HTTP destination reachable')", 'unlisted HTTP egress')
            if m['network'] == 'bridge':
                denied(name, "import socket\ntry:\n socket.getaddrinfo('example.com',443)\nexcept socket.gaierror:\n pass\nelse:\n raise AssertionError('external DNS reachable')", 'external DNS')
                allowed = json.loads((ROOT / 'servers' / name / m['permission_profile']).read_text())['network']['outbound']['allow_host']
                endpoints = [
                    'https://registry.npmjs.org/react',
                    'https://pub.dev/api/packages/http',
                    'https://api.nuget.org/v3/index.json',
                    'https://globalcdn.nuget.org/packages/xunit.2.9.3.nupkg',
                    'https://pypi.org/pypi/serena-agent/2.1.0/json',
                    'https://files.pythonhosted.org/packages/6f/95/0905a379bcde1d307b05627a2ff4ccabf18b98af3ed25da4a800c01fbd52/serena_agent-2.1.0-py3-none-any.whl',
                ]
                for url in endpoints:
                    if url.split('/')[2] not in allowed:
                        continue
                    exec_python(name, f"import urllib.request; r=urllib.request.urlopen(urllib.request.Request({url!r},method='HEAD'),timeout=20); assert r.status==200")
                    print(f'{name}: allow-listed {url.split("/")[2]} reachable', flush=True)
            for mount in m['mounts']:
                if mount['read_only']:
                    denied(name, f"from pathlib import Path\ntry:\n Path({(mount['target']+'/.write-check')!r}).write_text('test')\nexcept OSError:\n pass\nelse:\n raise AssertionError('read-only mount writable')", 'read-only mount write')
            for address in addresses:
                try:
                    sock = socket.create_connection((address, m['port']), timeout=1)
                except OSError:
                    continue
                else:
                    sock.close()
                    raise AssertionError(f'{name} reachable on LAN address {address}')
            assert addresses, 'no non-loopback host addresses available for LAN test'
            print(f'{name}: LAN connection refused on all {len(addresses)} non-loopback addresses', flush=True)
            if 'database' in m:
                exec_python(name, "import socket; socket.create_connection(('127.0.0.1', 1433), 3)")
                for address in ('127.0.0.1', *addresses):
                    try:
                        socket.create_connection((address, 1433), timeout=1).close()
                    except OSError:
                        continue
                    raise AssertionError(f'{name}: database reachable on {address}')
                print(f'{name}: database reachable inside the container only', flush=True)
        if {'serena_dotnet', 'serena_build_dotnet'} <= set(targets):
            for name in ('serena_dotnet', 'serena_build_dotnet'):
                marker = WORKSPACE / name / 'project' / f'.{name}-only'
                marker.write_text(name)
                created.append(marker)
            for name, peer in [('serena_dotnet', 'serena_build_dotnet'), ('serena_build_dotnet', 'serena_dotnet')]:
                exec_python(name, f"from pathlib import Path; assert Path('/project/.{name}-only').is_file(); assert not Path('/project/.{peer}-only').exists()")
                print(f'{name}: peer workspace inaccessible', flush=True)
    finally:
        for path in created:
            path.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
