# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6.0,<7"]
# ///
"""Inspect or update existing QQ command-panel descriptions. Credentials never appear in logs."""
import argparse
import datetime
import json
import os
import pathlib
import shlex
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

import yaml

HERE = pathlib.Path(__file__).resolve().parent
API = 'https://api.bot.qq.com'
TOKEN_URL = 'https://bots.qq.com/app/getAppAccessToken'


def read_env(file):
    result = {}
    if not file.exists():
        return result
    for raw in file.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        key, sep, value = line.partition('=')
        if not sep or not key.replace('_', 'a').isalnum() or key[0].isdigit():
            raise ValueError('Invalid dotenv entry')
        value = value.strip()
        if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
            value = value[1:-1]
        result[key] = value
    return result


def request(method, url, body=None, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'QQBot ' + token
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        try:
            data = json.loads(exc.read())
        except (ValueError, UnicodeDecodeError):
            data = {}
        raise ApiError(data.get('code', data.get('err_code')), exc.code) from None
    try:
        result = json.loads(raw) if raw else {}
    except ValueError:
        raise RuntimeError('API returned invalid JSON') from None
    code = result.get('code', result.get('err_code', 0))
    if code not in (None, 0, '0'):
        raise ApiError(code, 200, result.get('message') or result.get('err_msg'))
    return result


class ApiError(Exception):
    def __init__(self, code, status, message=None):
        self.code = str(code)
        super().__init__(f'QQ API error code={code}, HTTP={status}' + (f', message={str(message)[:160]}' if message else ''))


def remote_credentials(env, expected_id):
    host, user = env.get('REMOTE_HOST'), env.get('REMOTE_USER')
    root, instance = env.get('REMOTE_KOISHI_DIR'), env.get('QQ_ADAPTER_INSTANCE')
    if not host or host == 'your-server-ip' or not user or user == 'your_username' or not root or root.startswith('/path/to/'):
        raise ValueError('Configure remote SSH and REMOTE_KOISHI_DIR in scripts/.env')
    if not instance or instance.endswith(':example') or not instance.startswith(('adapter-qq:', 'adapter-qq-crack:')):
        raise ValueError('Select an enabled adapter-qq or adapter-qq-crack instance')
    remote_path = root.rstrip('/') + '/koishi.yml'
    proc = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ClearAllForwardings=yes', '-p', env.get('REMOTE_PORT', '22'),
                           f'{user}@{host}', 'cat -- ' + shlex.quote(remote_path)], capture_output=True, timeout=30, check=True)
    config = yaml.safe_load(proc.stdout)
    candidates = []
    def visit(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == instance and isinstance(child, dict):
                    candidates.append(child)
                elif not str(key).startswith('~'):
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)
    visit(config)
    if len(candidates) != 1:
        raise ValueError('Adapter instance missing, disabled, or ambiguous')
    conf = candidates[0]
    ident, secret = str(conf.get('id') or ''), conf.get('secret')
    if not ident or not isinstance(secret, str) or not secret or '${' in secret:
        raise ValueError('Adapter id/secret missing or indirect; configure explicit credentials')
    if conf.get('sandbox'):
        raise ValueError('Sandbox adapter: explicit production target required')
    if expected_id and ident != expected_id:
        raise ValueError('Fallback AppID differs from configured AppID')
    return ident, secret


def access_token(env):
    ident, secret = env.get('QQ_BOT_APP_ID', ''), env.get('QQ_BOT_SECRET', '')
    if ident == '123456789': ident = ''
    if secret == 'abcdefghijklmnopqrstuvwxyz': secret = ''
    if ident and secret:
        try:
            result = request('POST', TOKEN_URL, {'appId': ident, 'clientSecret': secret})
            if not result.get('access_token'): raise RuntimeError('Token response missing access_token')
            return ident, result['access_token'], 'dotenv'
        except ApiError as exc:
            if exc.code not in ('100007', '100016', '10004'):
                raise
            print('dotenv credentials rejected; checking configured SSH fallback', file=sys.stderr)
    ident, secret = remote_credentials(env, ident)
    result = request('POST', TOKEN_URL, {'appId': ident, 'clientSecret': secret})
    if not result.get('access_token'): raise RuntimeError('Token response missing access_token')
    return ident, result['access_token'], 'SSH/YAML'


def get_items(env):
    items = []
    for i in range(1, 21):
        name, desc = env.get(f'QQ_PANEL_{i}_NAME'), env.get(f'QQ_PANEL_{i}_DESC')
        if name is None and desc is None:
            if any(env.get(f'QQ_PANEL_{j}_NAME') is not None for j in range(i + 1, 21)):
                raise ValueError('Panel entries must be consecutive')
            break
        if not name or desc is None:
            raise ValueError(f'Incomplete panel entry {i}')
        width = lambda text: sum(1 if ord(c) < 128 else 2 for c in text)
        if width(name) > 14 or width(desc) > 30:
            print(f'Warning: panel entry {i} may exceed documented length; platform counting for emoji may differ', file=sys.stderr)
        items.append((name, desc))
    if not items or len({name for name, _ in items}) != len(items):
        raise ValueError('Panel entries must be nonempty and unique')
    return dict(items)


def list_panels(token, scope):
    result, cursor, seen = [], '', set()
    while True:
        query = urllib.parse.urlencode({'scope': scope, 'limit': 50, 'cursor': cursor})
        page = request('GET', API + '/v2/panels?' + query, token=token)
        result.extend(page.get('records') or [])
        cursor = page.get('next_cursor')
        if page.get('is_end') or not cursor: break
        if cursor in seen: raise RuntimeError('Repeated pagination cursor')
        seen.add(cursor)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Update uniquely selected existing panels')
    parser.add_argument('--scope', choices=['group', 'c2c', 'both'], default='both')
    args = parser.parse_args()
    local = read_env(HERE / '.env')
    if not local: raise ValueError('scripts/.env is required')
    env = {**read_env(HERE / '.env.example'), **local}
    # Real credentials and remote destinations must never fall back to example values.
    for key in ('QQ_BOT_APP_ID', 'QQ_BOT_SECRET', 'REMOTE_HOST', 'REMOTE_USER', 'REMOTE_KOISHI_DIR', 'QQ_ADAPTER_INSTANCE'):
        env[key] = local.get(key, '')
    legacy = local.get('REMOTE_MENU_DIR', '')
    suffix = '/data/qq-markdown-button-v2'
    if not env['REMOTE_KOISHI_DIR'] and legacy.endswith(suffix):
        env['REMOTE_KOISHI_DIR'] = legacy[:-len(suffix)]
    desired = get_items(env)
    ident, token, source = access_token(env)
    print(f'Credential source: {source}; AppID: …{ident[-4:]}')
    scopes = ['group', 'c2c'] if args.scope == 'both' else [args.scope]
    for scope in scopes:
        records = list_panels(token, scope)
        eligible = [r for r in records if r.get('target_type') == 'all']
        print(f'{scope}: {len(records)} panel(s), {len(eligible)} global')
        if len(eligible) != 1:
            print(f'{scope}: skipped; expected exactly one global panel')
            continue
        record = eligible[0]
        panel = record.get('panel') or {}
        items = panel.get('items') or []
        changes = []
        for item in items:
            name = str(item.get('name', '')).lstrip('/')
            if item.get('type') == 'command' and name in desired and item.get('desc', '') != desired[name]:
                changes.append((name, item.get('desc', ''), desired[name]))
        for name, old, new in changes:
            print(f'  {name}: {old} → {new}')
        if not changes:
            print('  no matching changes')
            continue
        if args.apply:
            backupdir = HERE / 'backups'
            backupdir.mkdir(mode=0o700, exist_ok=True)
            stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            backup = backupdir / f'qq-panel-{scope}-{stamp}.json'
            backup.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'  backup: {backup}')
            for item in items:
                name = str(item.get('name', '')).lstrip('/')
                if item.get('type') == 'command' and name in desired:
                    item['desc'] = desired[name]
            payload = {'panel': {'items': items, 'remark': panel.get('remark', '')}}
            panel_id = urllib.parse.quote(str(record['panel_id']), safe='')
            request('PUT', f'{API}/v2/panels/{panel_id}', payload, token=token)
            current = request('GET', f'{API}/v2/panels/{panel_id}', token=token)
            actual = {str(item.get('name', '')).lstrip('/'): item.get('desc', '') for item in (current.get('panel') or {}).get('items', []) if item.get('type') == 'command'}
            if any(actual.get(name) != new for name, _, new in changes):
                raise RuntimeError(f'{scope}: readback mismatch')
            print('  updated and verified')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, ApiError, OSError, subprocess.SubprocessError, urllib.error.URLError) as error:
        print(f'Error: {error}', file=sys.stderr)
        sys.exit(1)
