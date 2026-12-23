# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6.0,<7"]
# ///
# 📱 同步腾讯 QQ 客户端输入 / 时显示的指令面板及其描述。
# 💬 机器人发送的 Markdown 消息菜单由 sync-qq-markdown-message-menu.py 同步。
"""查看、对比或导出 QQ 客户端指令面板，仅 --apply 写回已有指令描述。"""
import argparse
import datetime
import json
import tempfile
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


def read_config(file):
    if not file.exists():
        return {}
    result = yaml.safe_load(file.read_text(encoding='utf-8'))
    if not isinstance(result, dict):
        raise ValueError('Invalid YAML configuration')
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
        code = data.get('code', data.get('err_code')) if isinstance(data, dict) else None
        raise ApiError(code, exc.code) from None
    try:
        result = json.loads(raw) if raw else {}
    except ValueError:
        raise RuntimeError('API returned invalid JSON') from None
    if not isinstance(result, dict):
        raise RuntimeError('Unexpected QQ API response')
    code = result.get('code', result.get('err_code', 0))
    if code not in (None, 0, '0'):
        raise ApiError(code, 200)
    return result


class ApiError(Exception):
    def __init__(self, code, status):
        self.code = str(code) if str(code).isdecimal() else 'unknown'
        super().__init__(f'QQ API error code={self.code}, HTTP={status}')


def remote_credentials(env, expected_id):
    host, user = env.get('REMOTE_HOST'), env.get('REMOTE_USER')
    root, instance = env.get('REMOTE_KOISHI_DIR'), env.get('QQ_ADAPTER_INSTANCE')
    if not host or host == 'your-server-ip' or not user or user == 'your_username' or not root or root.startswith('/path/to/'):
        raise ValueError('Configure remote SSH and koishi_dir in scripts/config.yaml')
    if not instance or instance.endswith(':example') or not instance.startswith(('adapter-qq:', 'adapter-qq-crack:')):
        raise ValueError('Select an enabled adapter-qq or adapter-qq-crack instance')
    remote_path = root.rstrip('/') + '/koishi.yml'
    proc = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ClearAllForwardings=yes', '-o', 'StrictHostKeyChecking=yes', '-p', env.get('REMOTE_PORT', '22'),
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


def access_token(env, allow_ssh=False):
    ident, secret = env.get('QQ_BOT_APP_ID', ''), env.get('QQ_BOT_SECRET', '')
    if ident == '123456789': ident = ''
    if secret == 'abcdefghijklmnopqrstuvwxyz': secret = ''
    if ident and secret:
        try:
            result = request('POST', TOKEN_URL, {'appId': ident, 'clientSecret': secret})
            if not result.get('access_token'): raise RuntimeError('Token response missing access_token')
            return ident, result['access_token'], 'config.yaml'
        except ApiError as exc:
            if exc.code not in ('100007', '100016', '10004'):
                raise
            if not allow_ssh:
                raise
    if not allow_ssh:
        raise ValueError('本机没有完整凭证。仅在获得 SSH 授权后才可加 --allow-ssh。')
    ident, secret = remote_credentials(env, ident)
    result = request('POST', TOKEN_URL, {'appId': ident, 'clientSecret': secret})
    if not result.get('access_token'): raise RuntimeError('Token response missing access_token')
    return ident, result['access_token'], 'SSH/YAML'


def normalize_items(entries):
    """Whitelist public fields and retain the order returned by QQ."""
    if not isinstance(entries, list) or len(entries) > 20:
        raise ValueError('Expected a command list with at most 20 entries')
    result, seen = {}, set()
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            raise ValueError(f'Invalid command #{index}')
        name, desc = entry.get('name'), entry.get('description')
        if not isinstance(name, str) or not isinstance(desc, str):
            raise ValueError(f'Invalid command #{index}')
        name = name.strip().lstrip('/').strip()
        if not name or name.lower() in seen or '\n' in name or '\r' in name:
            raise ValueError(f'Empty, multiline or duplicate command #{index}')
        seen.add(name.lower())
        result[name] = desc
    return result


def configured_items(config, scope):
    panel = config.get('command_panel')
    if isinstance(panel, dict):
        panel = panel.get(scope) if panel.get(scope) is not None else panel.get('shared')
    return normalize_items(panel)


def command_items(record):
    panel = record.get('panel')
    items = panel.get('items') if isinstance(panel, dict) else None
    if not isinstance(items, list) or any(not isinstance(it, dict) or not it.get('type') for it in items):
        raise ValueError('Missing or malformed QQ panel items')
    return normalize_items([
        {'name': item.get('name'), 'description': item.get('desc', '')}
        for item in items if item['type'] == 'command'
    ])


def compare(before, after):
    lines = []
    for name, desc in after.items():
        if name not in before:
            lines.append(f'+ /{name}')
        elif desc != before[name]:
            lines.append(f'~ /{name} 描述变化：{before[name]} → {desc}')
    for name in before:
        if name not in after:
            lines.append(f'- /{name}')
    # Ignore index shifts due only to inserted/removed entries.
    old = [key for key in before if key in after]
    new = [key for key in after if key in before]
    if old != new:
        lines.append('↕ 共有指令顺序变化：' + ' → '.join(new))
    return lines


def report(label, differences):
    print(label)
    for line in differences or ['一致']:
        print('  ' + line)


def export_panels(panels, directory):
    directory.mkdir(parents=True, exist_ok=True)
    for scope, entries in panels.items():
        public = [{'name': name, 'description': desc} for name, desc in entries.items()]
        target = directory / f'{scope}.json'
        with tempfile.NamedTemporaryFile('w', dir=directory, encoding='utf-8', newline='\n', delete=False) as file:
            tmp = pathlib.Path(file.name)
            json.dump(public, file, ensure_ascii=False, indent=2)
            file.write('\n')
        try:
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
        print(f'已导出 {scope}.json（{len(public)} 条指令）')


def list_panels(token, scope):
    result, cursor, seen = [], '', set()
    while True:
        query = urllib.parse.urlencode({'scope': scope, 'limit': 50, 'cursor': cursor})
        page = request('GET', API + '/v2/panels?' + query, token=token)
        records = page.get('records') or []
        if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
            raise ValueError('Malformed QQ panel list')
        result.extend(records)
        cursor = page.get('next_cursor')
        if page.get('is_end') or not cursor: break
        if cursor in seen: raise RuntimeError('Repeated pagination cursor')
        seen.add(cursor)
    return result


def apply_descriptions(scope, token, record, desired, current):
    changes = {name: desc for name, desc in desired.items() if name in current and current[name] != desc}
    if not changes:
        print(f'{scope}: 没有需要写回的同名指令描述')
        return
    def width(text):
        return sum(1 if ord(c) < 128 else 2 for c in text)
    for name, desc in changes.items():
        if width(name) > 14 or width(desc) > 30:
            print(f'{scope}: /{name} 名称或描述可能过长，表情计数以平台为准。', file=sys.stderr)
    backupdir = HERE / 'backups'
    backupdir.mkdir(mode=0o700, exist_ok=True)
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    backup = backupdir / f'qq-panel-{scope}-{stamp}.json'
    backup.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    panel = record['panel']
    for item in panel['items']:
        name = str(item.get('name', '')).strip().lstrip('/').strip()
        if item.get('type') == 'command' and name in changes:
            item['desc'] = changes[name]
    payload = {'panel': {'items': panel['items'], 'remark': panel.get('remark', '')}}
    panel_id = urllib.parse.quote(str(record['panel_id']), safe='')
    request('PUT', f'{API}/v2/panels/{panel_id}', payload, token=token)
    updated = command_items(request('GET', f'{API}/v2/panels/{panel_id}', token=token))
    if any(updated.get(name) != desc for name, desc in changes.items()):
        raise RuntimeError(f'{scope}: readback mismatch')
    print(f'{scope}: 已备份并验证更新')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='只更新匹配的指令描述，需单独授权')
    parser.add_argument('--scope', choices=['group', 'c2c', 'both'], default='both')
    parser.add_argument('--export', action='store_true', help='导出公开指令到本地，不修改腾讯面板')
    parser.add_argument('--check', action='store_true', help='检查差异，存在差异时退出码为 1')
    parser.add_argument('--allow-ssh', action='store_true', help='仅获授权后允许通过 SSH 回退读取凭证')
    args = parser.parse_args(argv)
    if args.apply and (args.export or args.check):
        parser.error('--apply 不能与只读选项 --export 或 --check 同用')
    local = read_config(HERE / 'config.yaml')
    if not local:
        raise ValueError('scripts/config.yaml is required')
    config = {**read_config(HERE / 'config.example.yaml'), **local}
    scopes = ['group', 'c2c'] if args.scope == 'both' else [args.scope]
    desired = {scope: configured_items(config, scope) for scope in scopes}
    remote, qq = local.get('remote') or {}, local.get('qq') or {}
    if not isinstance(remote, dict) or not isinstance(qq, dict):
        raise ValueError('Invalid remote or qq configuration')
    env = {'REMOTE_HOST': remote.get('host', ''), 'REMOTE_PORT': str(remote.get('port', 22)),
           'REMOTE_USER': remote.get('user', ''), 'REMOTE_KOISHI_DIR': remote.get('koishi_dir', ''),
           'QQ_BOT_APP_ID': str(qq.get('app_id') or ''), 'QQ_BOT_SECRET': qq.get('secret') or '',
           'QQ_ADAPTER_INSTANCE': qq.get('adapter_instance', '')}
    _, token, source = access_token(env, args.allow_ssh)
    print(f'凭证来源：{source}')
    records, panels = {}, {}
    # Resolve every requested scope before changing any local snapshot or remote panel.
    for scope in scopes:
        eligible = [r for r in list_panels(token, scope) if r.get('target_type') == 'all']
        if len(eligible) != 1:
            raise ValueError(f'{scope}: 需要唯一全局面板，实际找到 {len(eligible)} 个')
        if args.apply and not eligible[0].get('panel_id'):
            raise ValueError(f'{scope}: 缺少面板标识')
        records[scope] = eligible[0]
        panels[scope] = command_items(eligible[0])

    different = False
    for scope, current in panels.items():
        changes = compare(desired[scope], current)
        report(f'{scope} · 本地配置 → 腾讯（{len(current)} 条指令）', changes)
        different |= bool(changes)
    if len(panels) == 2:
        report('腾讯群聊 → 腾讯私聊', compare(panels['group'], panels['c2c']))
    if args.export:
        export_panels(panels, HERE.parent / 'menu' / 'command-panel')
    if args.apply:
        for scope in scopes:
            apply_descriptions(scope, token, records[scope], desired[scope], panels[scope])
    return 1 if args.check and different else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (yaml.YAMLError, subprocess.SubprocessError, OSError) as error:
        print(f'读取配置、连接或文件操作失败（{type(error).__name__}），请检查本机设置。', file=sys.stderr)
        sys.exit(2)
    except (ValueError, RuntimeError, ApiError) as error:
        print(f'Error: {error}', file=sys.stderr)
        sys.exit(2)
