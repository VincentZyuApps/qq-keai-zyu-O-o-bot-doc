# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6.0,<7"]
# ///
"""Offline tests. No real configuration, SSH or QQ API access."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('panels', Path(__file__).with_name('sync-qq-client-command-panels.py'))
panels = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panels)


def record(*names):
    return {'panel_id': 'private', 'target_type': 'all', 'panel': {
        'remark': 'private', 'items': [
            {'name': '/' + name, 'desc': '描述', 'type': 'command', 'extra': 'private'} for name in names
        ] + [{'type': 'link', 'url': 'private'}]
    }}


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        scripts = root / 'scripts'
        scripts.mkdir()
        self.out = root / 'menu' / 'command-panel'
        self.enterContext(patch.object(panels, 'HERE', scripts))
        (scripts / 'config.yaml').write_text(
            'qq: {app_id: "test", secret: "test"}\ncommand_panel: [{name: 帮助, description: 描述}]\n',
            encoding='utf-8')
        self.ssh = self.enterContext(patch.object(panels, 'remote_credentials', side_effect=AssertionError))
        self.api = self.enterContext(patch.object(panels, 'request'))

    def respond(self, *records):
        self.api.side_effect = [{'access_token': 'dummy'}] + [{'records': page} for page in records]

    def test_read_only_both_and_sanitized_export(self):
        self.respond([record('帮助')], [record('关于', '帮助')])
        self.assertEqual(panels.main(['--check', '--export']), 1)
        self.assertEqual([call.args[0] for call in self.api.call_args_list], ['POST', 'GET', 'GET'])
        self.assertEqual(json.loads((self.out / 'c2c.json').read_text(encoding='utf-8')),
                         [{'name': '关于', 'description': '描述'}, {'name': '帮助', 'description': '描述'}])
        self.assertTrue((self.out / 'group.json').exists())

    def test_check_only(self):
        self.respond([record('帮助')])
        self.assertEqual(panels.main(['--scope', 'group', '--check']), 0)
        self.assertFalse(self.out.exists())

    def test_intentional_difference_between_scopes_is_not_drift(self):
        (panels.HERE / 'config.yaml').write_text(
            'qq: {app_id: "test", secret: "test"}\ncommand_panel:\n'
            '  shared: [{name: 帮助, description: 描述}]\n'
            '  c2c: [{name: 私聊, description: 描述}]\n', encoding='utf-8')
        self.respond([record('帮助')], [record('私聊')])
        self.assertEqual(panels.main(['--check']), 0)

    def test_ssh_fallback_requires_explicit_flag_even_on_auth_error(self):
        self.api.side_effect = panels.ApiError('100007', 401)
        with self.assertRaises(panels.ApiError):
            panels.main([])
        self.ssh.assert_not_called()
        self.ssh.side_effect = None
        self.ssh.return_value = ('test', 'dummy')
        self.api.side_effect = [panels.ApiError('100007', 401), {'access_token': 'dummy'},
                                {'records': [record('帮助')]}]
        self.assertEqual(panels.main(['--scope', 'group', '--allow-ssh', '--check']), 0)
        self.ssh.assert_called_once()

    def test_malformed_response_does_not_expose_fields(self):
        self.assertNotIn('private', str(panels.ApiError('private', 401)))
        self.respond([{'target_type': 'all', 'panel': 'private'}])
        with self.assertRaisesRegex(ValueError, 'malformed QQ panel items'):
            panels.main(['--export', '--scope', 'group'])
        self.assertFalse(self.out.exists())

    def test_second_scope_failure_preserves_both(self):
        self.respond([record('帮助')], [record('一'), record('二')])
        with self.assertRaises(ValueError):
            panels.main(['--export'])
        self.assertFalse(self.out.exists())

    def test_diff(self):
        changes = panels.compare({'a': '', 'b': '', 'c': ''}, {'d': '', 'b': 'new', 'a': ''})
        self.assertEqual([line[0] for line in changes], ['+', '~', '-', '↕'])
        self.assertEqual(panels.compare({'b': ''}, {'a': '', 'b': ''}), ['+ /a'])

    def test_shared_and_empty_override(self):
        config = {'command_panel': {'shared': [{'name': '/a', 'description': ''}], 'group': None, 'c2c': []}}
        self.assertEqual(panels.configured_items(config, 'group'), {'a': ''})
        self.assertEqual(panels.configured_items(config, 'c2c'), {})
        with self.assertRaises(ValueError):
            panels.command_items(record('a', 'A'))

    def test_no_implicit_ssh_or_write(self):
        with self.assertRaises(ValueError):
            panels.access_token({})
        for flag in ['--export', '--check']:
            with self.assertRaises(SystemExit):
                panels.main([flag, '--apply'])
        self.api.assert_not_called()
        self.ssh.assert_not_called()

    def test_explicit_apply_changes_only_matching_descriptions(self):
        original = record('帮助', '其他')
        original['panel']['items'][0]['desc'] = '旧'
        self.api.side_effect = [{'access_token': 'dummy'}, {'records': [original]}, {}, record('帮助', '其他')]
        self.assertEqual(panels.main(['--scope', 'group', '--apply']), 0)
        self.assertEqual(self.api.call_args_list[2].args[0], 'PUT')
        self.assertEqual(self.api.call_args_list[2].args[2]['panel'], record('帮助', '其他')['panel'])
        self.assertEqual(len(list((panels.HERE / 'backups').glob('*.json'))), 1)

    def test_repeated_cursor_stops(self):
        self.api.return_value = {'records': [], 'next_cursor': 'again'}
        with self.assertRaises(RuntimeError):
            panels.list_panels('dummy', 'group')


if __name__ == '__main__':
    unittest.main()
