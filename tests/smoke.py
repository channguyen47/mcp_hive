#!/usr/bin/env python3
"""MCP SDK 2.4 end-to-end smoke tests against the actual ToolHive endpoints."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import subprocess
import time

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parent.parent


def manifest(name):
    return json.loads((ROOT / 'servers' / name / 'server.yaml').read_text())


@asynccontextmanager
async def session(name):
    m = manifest(name)
    start = time.monotonic()
    token = subprocess.run([str(ROOT / 'bin/mcpctl'), 'token', name], check=True, text=True, capture_output=True).stdout.strip()
    http = httpx2.AsyncClient(headers={'Authorization': f'Bearer {token.split("=", 1)[1]}'}, timeout=httpx2.Timeout(30, read=300))
    async with http, streamable_http_client(f'http://{m["host"]}:{m["port"]}{m["path"]}', http_client=http) as streams:
        async with ClientSession(*streams[:2], read_timeout_seconds=m['call_timeout_s']) as client:
            info = await client.initialize()
            tools = (await client.list_tools()).tools
            expected = {tool for profile in m['profiles'].values() for tool in profile['tools']}
            actual = {tool.name for tool in tools}
            assert actual == expected, f'{name}: unexpected catalogue {actual ^ expected}'
            print(f'{name}: initialized {info.server_info.name} ({info.protocol_version}); '
                  f'{len(actual)} tools in {time.monotonic()-start:.2f}s', flush=True)
            yield client


async def call(client, tool, args, *, contains=()):
    start = time.monotonic()
    result = await client.call_tool(tool, args)
    text = '\n'.join(item.text for item in result.content if item.type == 'text')
    if result.structured_content:
        text += '\n' + json.dumps(result.structured_content)
    assert not result.is_error, f'{tool}: {text}'
    for expected in contains:
        assert expected.lower() in text.lower(), f'{tool} expected {expected!r}: {text}'
    print(f'  {tool} {time.monotonic()-start:.2f}s: {text[:1200]}', flush=True)
    return text


async def reference():
    async with session('reference') as client:
        await call(client, 'get_current_time', {'timezone': 'UTC'}, contains=('UTC',))


async def navigation(name):
    python = name == 'serena_python'
    path = 'sample_pkg/pricing.py' if python else 'Sample.Core/Pricing.cs'
    interface = 'PriceRule' if python else 'IPriceRule'
    method = 'DiscountPrice/total' if python else 'DiscountPrice/Total'
    references = 'orders.py' if python else 'Order.cs'
    async with session(name) as client:
        first = time.monotonic()
        await call(client, 'get_symbols_overview', {'relative_path': path, 'depth': 2}, contains=(interface, 'DiscountPrice'))
        print(f'{name}: first semantic query {time.monotonic()-first:.2f}s', flush=True)
        await call(client, 'find_symbol', {'name_path_pattern': method, 'relative_path': path, 'include_body': True},
                   contains=('price', 'DiscountPrice'))
        await call(client, 'find_symbol', {'name_path_pattern': interface, 'relative_path': path})
        # Serena C# may include the namespace in the full name path. The tools
        # accept an unambiguous suffix, so the test also works with a namespace.
        await call(client, 'find_referencing_symbols', {'name_path': interface, 'relative_path': path},
                   contains=(references,))
        if python:
            # The pinned Pyright 1.1.403 does not implement this LSP request.
            result = await client.call_tool('find_implementations', {'name_path': interface, 'relative_path': path})
            detail = '\n'.join(item.text for item in result.content if item.type == 'text')
            assert result.is_error and 'Unhandled method textDocument/implementation' in detail, detail
            print('  find_implementations: Pyright 1.1.403 does not implement this request (documented limitation)', flush=True)
            await call(client, 'find_referencing_symbols', {'name_path': interface, 'relative_path': path},
                       contains=('StandardPrice', 'DiscountPrice'))
        else:
            await call(client, 'find_implementations', {'name_path': interface, 'relative_path': path},
                       contains=('StandardPrice', 'DiscountPrice'))
        if name != 'serena_build_dotnet':
            try:
                result = await client.call_tool('execute_shell_command', {'command': 'true'})
            except Exception as exc:
                print(f'{name}: forbidden shell tool denied ({type(exc).__name__})', flush=True)
            else:
                assert result.is_error, f'{name}: forbidden shell tool allowed'
                print(f'{name}: forbidden shell tool denied', flush=True)


async def shell(client, command, expected_code=0, *, contains=()):
    text = await call(client, 'execute_shell_command', {'command': command}, contains=contains)
    output = json.loads(text.splitlines()[0])
    assert output['return_code'] == expected_code, f'{command}: {output}'
    return output


async def build():
    path = 'Sample.Core/Pricing.cs'
    method = 'DiscountPrice/Total'
    async with session('serena_build_dotnet') as client:
        found = await call(client, 'find_symbol', {'name_path_pattern': method, 'relative_path': path, 'include_body': True},
                           contains=('DiscountPrice', 'Total'))
        # Make the test repeatable on the dedicated writable sample copy.
        if 'price * 9 / 10' in found:
            await call(client, 'replace_symbol_body', {'name_path': method, 'relative_path': path,
                       'body': 'public int Total(int price) => price;'})
        await shell(client, 'dotnet build --no-restore', contains=('Build succeeded',))
        await shell(client, 'dotnet test --no-restore', expected_code=1, contains=('Failed', 'DiscountTotal'))
        await call(client, 'find_symbol', {'name_path_pattern': method, 'relative_path': path, 'include_body': True})
        await call(client, 'replace_symbol_body', {'name_path': method, 'relative_path': path,
                   'body': 'public int Total(int price) => price * 9 / 10;'})
        await shell(client, 'dotnet build --no-restore', contains=('Build succeeded',))
        await shell(client, 'dotnet test --no-restore', contains=('Passed',))
        await shell(client, 'dotnet run --project Sample.App --no-restore', contains=('Discounted total: 900',))


async def reconnect():
    stopped = False
    interrupted = False
    try:
        async with session('reference') as client:
            await call(client, 'get_current_time', {'timezone': 'UTC'})
            subprocess.run([str(ROOT / 'bin/mcpctl'), 'stop', 'reference'], check=True)
            stopped = True
            try:
                await asyncio.wait_for(client.call_tool('get_current_time', {'timezone': 'UTC'}), 10)
            except Exception as exc:
                interrupted = True
                print(f'Existing MCP session interrupted as expected: {type(exc).__name__}', flush=True)
            else:
                raise AssertionError('Old MCP session survived a stopped server')
    except ExceptionGroup as exc:
        # The SDK's transport task can surface a connection failure when its
        # context exits, rather than at the call itself.
        def leaves(group):
            for error in group.exceptions:
                if isinstance(error, BaseExceptionGroup):
                    yield from leaves(error)
                else:
                    yield error
        errors = list(leaves(exc))
        if not stopped or any(isinstance(error, AssertionError) for error in errors):
            raise
        if not all(type(error).__name__ in {'ConnectError', 'ReadError', 'MCPError', 'TimeoutError', 'RemoteProtocolError'} for error in errors):
            raise
        interrupted = True
        print(f'Existing MCP transport interrupted: {[type(error).__name__ for error in errors]}', flush=True)
    finally:
        if stopped:
            subprocess.run([str(ROOT / 'bin/mcpctl'), 'apply', 'reference'], check=True)
    assert interrupted, 'No interrupted session observed'
    await reference()
    print('Reference reconnected successfully', flush=True)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('targets', nargs='*', metavar='SERVER_OR_RECONNECT')
    args = parser.parse_args()
    for target in args.targets:
        if target not in {'reference', 'serena_python', 'serena_dotnet', 'serena_build_dotnet', 'reconnect'}:
            parser.error(f'unknown test target {target}')
    for name in args.targets or ['reference', 'serena_python', 'serena_dotnet', 'serena_build_dotnet', 'reconnect']:
        if name == 'reference':
            await reference()
        elif name == 'reconnect':
            await reconnect()
        elif name == 'serena_build_dotnet':
            await build()
        else:
            await navigation(name)


if __name__ == '__main__':
    asyncio.run(main())
