# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6.0,<7"]
# ///
# 💬 通过 SSH/SCP 同步 Koishi 机器人发送的 Markdown 消息菜单文件。
# 📱 QQ 客户端输入 / 时的指令面板由 sync-qq-client-command-panels.py 同步。
"""Sync QQ Markdown menu files with Koishi over OpenSSH SCP."""
import argparse
import pathlib
import posixpath
import re
import shutil
import subprocess
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent


def read_config(file):
    if not file.exists():
        return {}
    data = yaml.safe_load(file.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError(f'Invalid YAML configuration: {file.name}')
    return data


def sync(config, push, selected=None):
    remote = config.get('remote') or {}
    host, user, root = remote.get('host'), remote.get('user'), remote.get('koishi_dir')
    port = str(remote.get('port', 22))
    relative = remote.get('menu_relative_dir', 'data/qq-markdown-button-v2')
    if not isinstance(host, str) or not re.fullmatch(r'[A-Za-z0-9._-]+', host) or host == 'your-server-ip':
        raise ValueError('Invalid remote host')
    if not isinstance(user, str) or not re.fullmatch(r'[A-Za-z0-9._-]+', user) or user == 'your_username':
        raise ValueError('Invalid remote user')
    if not port.isdigit() or not 1 <= int(port) <= 65535:
        raise ValueError('Invalid remote port')
    if not isinstance(root, str) or not root.startswith('/') or root.startswith('/path/to/'):
        raise ValueError('Invalid remote koishi_dir')
    if not isinstance(relative, str) or relative.startswith('/') or '..' in relative.split('/'):
        raise ValueError('Invalid remote menu_relative_dir')
    names = config.get('markdown_menus')
    if not isinstance(names, list) or not names or any(not isinstance(n, str) or not n or n in ('.', '..') or any(c in n for c in '/\\\r\n') for n in names) or len(names) != len(set(names)):
        raise ValueError('Invalid markdown_menus')
    if selected:
        if selected not in names:
            raise ValueError('Selected menu is not configured')
        names = [selected]
    local_root = (HERE.parent / config.get('local_menu_dir', 'menu')).resolve()
    remote_root = posixpath.join(root, relative)
    failures = []

    def transfer(local, remote_path, upload):
        # OpenSSH defaults to SFTP: the remote path is passed as a single argument.
        remote_arg = f'{user}@{host}:{remote_path}'
        args = ['scp', '-P', port, '-o', 'BatchMode=yes', '-o', 'ClearAllForwardings=yes']
        args += [str(local), remote_arg] if upload else [remote_arg, str(local)]
        subprocess.run(args, check=True)

    for name in names:
        local = local_root / name / 'raw'
        remote_dir = posixpath.join(remote_root, name, 'raw')
        if push:
            md = local / 'raw-markdown.md'
            if md.exists():
                transfer(md, posixpath.join(remote_dir, md.name), True)
                no_kb = local / 'raw-without-keyboard.md'
                transfer(no_kb if no_kb.exists() else md, posixpath.join(remote_dir, 'raw-without-keyboard.md'), True)
            json_file = local / 'raw-markdown.json'
            if json_file.exists():
                transfer(json_file, posixpath.join(remote_dir, json_file.name), True)
        else:
            local.mkdir(parents=True, exist_ok=True)
            for filename in ('raw-markdown.md', 'raw-markdown.json'):
                target = local / filename
                try:
                    transfer(target, posixpath.join(remote_dir, filename), False)
                    if filename == 'raw-markdown.md':
                        shutil.copyfile(target, local / 'raw-without-keyboard.md')
                except subprocess.CalledProcessError:
                    failures.append(f'{name}/{filename}')
                    print(f'⚠️ 无法获取 {name}/{filename}', file=sys.stderr)
        print(f'✅ 已处理 {name}')
    if failures:
        raise RuntimeError(f'同步不完整：{len(failures)} 个文件失败')
    print('🎉 文件同步完成，请在 QQ 中验证菜单显示。')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('direction', nargs='?', choices=['pull', 'push'], default='pull')
    parser.add_argument('-r', '--reverse', action='store_true', help='push (兼容旧用法)')
    parser.add_argument('--menu', help='只同步指定菜单')
    args = parser.parse_args()
    local_file = HERE / 'config.yaml'
    if not local_file.exists():
        raise ValueError('请先创建 scripts/config.yaml')
    example = read_config(HERE / 'config.example.yaml')
    local = read_config(local_file)
    config = {**example, **local, 'remote': local.get('remote') or {}}
    sync(config, args.reverse or args.direction == 'push', args.menu)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, yaml.YAMLError) as error:
        print(f'❌ {error}', file=sys.stderr)
        sys.exit(1)
