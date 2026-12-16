const fs = require('fs');
const path = require('path');
const YAML = require('yaml');

function readConfig(file) {
  if (!fs.existsSync(file)) return {};
  const value = YAML.parse(fs.readFileSync(file, 'utf8'));
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Invalid YAML configuration');
  return value;
}
function loadConfig() {
  const example = readConfig(path.join(__dirname, 'config.example.yaml'));
  const local = readConfig(path.join(__dirname, 'config.yaml'));
  // Private connection and credentials never inherit example placeholders.
  return { ...example, ...local, remote: local.remote || {}, qq: local.qq || {} };
}
function menuNames(config) {
  const names = config.markdown_menus;
  if (!Array.isArray(names) || !names.length || names.some(x => typeof x !== 'string' || !x || x === '.' || x === '..' || /[\\/\r\n]/.test(x)) || new Set(names).size !== names.length) throw new Error('Invalid markdown_menus');
  return names;
}
function panelItems(config) {
  const items = config.command_panel;
  if (!Array.isArray(items) || items.length > 20 || items.some(x => !x || typeof x.name !== 'string' || !x.name || typeof x.description !== 'string')) throw new Error('Invalid command_panel');
  if (new Set(items.map(x => x.name)).size !== items.length) throw new Error('Duplicate command_panel name');
  return items.map(({ name, description }) => ({ name, description }));
}
module.exports = { loadConfig, menuNames, panelItems };
