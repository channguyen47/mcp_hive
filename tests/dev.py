#!/usr/bin/env python3
"""The development server end to end, through MCP as an agent uses it: every stack built and tested,
symbols in every language, a bug found and fixed, servers run, and the command time limit.

    tests/.venv/bin/python tests/dev.py [part ...]     parts: check symbols fix run limits (default: all)"""
import asyncio
import json
import subprocess
import sys
import time

from smoke import call, session

NAME = 'serena_dev'
FOLDERS = ('api', 'web', 'mobile', 'report')


async def shell(client, command, code=0, contains=()):
    start = time.monotonic()
    result = await client.call_tool('execute_shell_command', {'command': command})
    text = '\n'.join(item.text for item in result.content if item.type == 'text')
    assert not result.is_error, f'{command}: {text}'
    out = json.loads(text)
    shown = out['stdout'] + (out.get('stderr') or '')
    print(f'  $ {command}  -> {out["return_code"]} in {time.monotonic() - start:.1f}s\n      '
          + '\n      '.join(shown.strip().splitlines()[-6:]), flush=True)
    assert out['return_code'] == code, shown[-3000:]
    for expected in contains:
        assert expected in shown, f'{command}: no {expected!r} in {shown[-3000:]}'
    return shown


async def check(client):
    await shell(client, 'db reset', contains=('seed.sql loaded',))
    for folder in FOLDERS:
        await shell(client, f'check {folder}', contains=('PASS',))


async def symbols(client):
    for symbol, path, user in (('SqlShop/PlaceOrderAsync', 'api/Shop.Api/Shop.cs', 'Program.cs'),
                               ('fetchProducts', 'web/src/api.ts', 'main.tsx'),
                               ('Product/soldOut', 'mobile/lib/product.dart', 'product_list.dart'),
                               ('by_product', 'report/shop_report/sales.py', 'test_sales.py')):
        await call(client, 'find_symbol', {'name_path_pattern': symbol, 'relative_path': path, 'include_body': True},
                   contains=(symbol.split('/')[-1],))
        await call(client, 'find_referencing_symbols', {'name_path': symbol, 'relative_path': path}, contains=(user,))


async def fix(client):
    where = {'name_path': 'by_product', 'relative_path': 'report/shop_report/sales.py'}
    good = (await call(client, 'find_symbol', {'name_path_pattern': 'by_product', 'relative_path': where['relative_path'],
                                               'include_body': True}, contains=('order.quantity *',)))
    body = json.loads(good.splitlines()[0])[0]['body']
    await call(client, 'replace_symbol_body', {**where, 'body': body.replace('order.quantity * ', '')})
    await shell(client, 'check report', code=1, contains=('FAIL', 'test_sales_are_summed'))
    await call(client, 'replace_symbol_body', {**where, 'body': body})
    await shell(client, 'check report', contains=('PASS',))
    await shell(client, 'git status --short && git log --oneline', contains=('Starting point',))


async def run(client):
    api = 'http://127.0.0.1:5000'
    await shell(client, 'db reset', contains=('seed.sql loaded',))
    await shell(client, f'serve start api --port 5000 -- dotnet run --project api/Shop.Api --urls {api}', contains=('runs on',))
    await shell(client, f'curl -s {api}/products', contains=('Lụa tơ tằm',))
    await shell(client, 'cd web && npm run e2e', contains=('1 passed',))
    await shell(client, 'python -m shop_report', contains=('Lụa tơ tằm',))
    await shell(client, 'serve stop api && serve list', contains=('nothing runs',))
    await shell(client, 'cd mobile && flutter build web --no-web-resources-cdn', contains=('Built build/web',))


async def limits(_):
    code = ("import time; from serena.util.shell import execute_shell_command as e; t = time.time(); "
            "r = e('sleep 777 & sleep 777', capture_stderr=True); import subprocess; "
            "assert r.return_code == 124 and 'serve start' in r.stderr and time.time() - t < 10, r; "
            "assert subprocess.run(['pgrep', '-x', 'sleep']).returncode == 1, 'left running'; "
            "r = e('seq 100000'); assert len(r.stdout) < 13000 and r.stdout.endswith('100000\\n'), len(r.stdout)")
    subprocess.run(['docker', 'exec', '-e', 'COMMAND_TIMEOUT_S=2', NAME, '/opt/serena/bin/python', '-c', code], check=True)
    print('  a command past its limit is killed with what it started; a long output keeps its end', flush=True)


async def main():
    parts = {'check': check, 'symbols': symbols, 'fix': fix, 'run': run, 'limits': limits}
    async with session(NAME) as client:
        for name in sys.argv[1:] or parts:
            start = time.monotonic()
            await parts[name](client)
            print(f'{name}: passed in {time.monotonic() - start:.0f}s', flush=True)


if __name__ == '__main__':
    asyncio.run(main())
