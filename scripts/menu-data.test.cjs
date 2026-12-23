const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { test } = require('node:test');
const { buildMenus } = require('./update-qq-markdown-menu-data.cjs');
const { loadConfig } = require('./menu-config.cjs');

const help = { name: '帮助菜单', description: '帮助' };
const about = { name: '关于bot', description: '介绍' };
const config = { markdown_menus: [help.name], command_panel: { shared: [help], group: null, c2c: [about] } };

function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'qq-panels-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return { dir, write(file, value) {
    const target = path.join(dir, file);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, typeof value === 'string' ? value : JSON.stringify(value));
  } };
}

test('生成器只保留公开配置，解析错误不回显原文', t => {
  const { dir, write } = fixture(t);
  write('config.example.yaml', config);
  write('config.yaml', { remote: { host: 'private' }, qq: { secret: 'private' } });
  assert.deepEqual(loadConfig(dir), config);
  write('config.yaml', 'qq: { secret: [private');
  assert.throws(() => loadConfig(dir), { message: 'Cannot read YAML configuration: config.yaml' });
});

test('缺少快照时，两个场景分别支持公共、独立和旧版列表配置', t => {
  const { dir } = fixture(t);
  const { panels } = buildMenus(config, dir);
  assert.deepEqual(panels.group, { source: 'config', items: [help] });
  assert.deepEqual(panels.c2c, { source: 'config', items: [about] });
  assert.deepEqual(buildMenus({ ...config, command_panel: [help] }, dir).panels.c2c.items, [help]);
  assert.deepEqual(buildMenus({ ...config, command_panel: { shared: [help], group: [] } }, dir).panels.group.items, []);
});

test('逐场景读取快照，保留空列表、顺序，只导出公开字段', t => {
  const { dir, write } = fixture(t);
  write('command-panel/group.json', [{ ...about, extra: 'omit' }, help]);
  const { panels } = buildMenus(config, dir);
  assert.deepEqual(panels.group, { source: 'snapshot', items: [about, help] });
  assert.equal(panels.c2c.source, 'config');
  write('command-panel/c2c.json', []);
  assert.deepEqual(buildMenus(config, dir).panels.c2c, { source: 'snapshot', items: [] });
});

test('坏快照和重复指令立即报错，避免静默回退', t => {
  const { dir, write } = fixture(t);
  for (const bad of ['{', null, [help, help], [help, { ...help, name: '/帮助菜单' }]]) {
    write('command-panel/group.json', bad);
    assert.throws(() => buildMenus(config, dir));
  }
});

test('私聊回复可以单独替换正文并复用公共键盘', t => {
  const { dir, write } = fixture(t);
  write('帮助菜单/raw/raw-markdown.md', '公共');
  write('帮助菜单/raw/raw-markdown.json', { keyboard: {} });
  write('帮助菜单/c2c/raw-markdown.md', '私聊');
  const { messages, overrides } = buildMenus(config, dir);
  assert.equal(messages[help.name].markdown, '公共');
  assert.equal(overrides.group[help.name], undefined);
  assert.equal(overrides.c2c[help.name].markdown, '私聊');
  assert.deepEqual(overrides.c2c[help.name].keyboard, messages[help.name].keyboard);
});
