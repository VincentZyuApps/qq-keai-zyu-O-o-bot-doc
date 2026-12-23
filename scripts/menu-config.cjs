const fs = require('fs');
const path = require('path');
const YAML = require('yaml');

function readConfig(file) {
  if (!fs.existsSync(file)) return {};
  // Parser diagnostics must not echo lines from the private configuration.
  let value;
  try {
    value = YAML.parse(fs.readFileSync(file, 'utf8'), { prettyErrors: false, logLevel: 'error' });
  } catch {
    throw new Error('Cannot read YAML configuration: ' + path.basename(file));
  }
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Invalid YAML configuration');
  return value;
}
function loadConfig(dir = __dirname) {
  const example = readConfig(path.join(dir, 'config.example.yaml'));
  const local = readConfig(path.join(dir, 'config.yaml'));
  const { markdown_menus, command_panel } = { ...example, ...local };
  return { markdown_menus, command_panel };
}
function menuNames(config) {
  const names = config.markdown_menus;
  if (!Array.isArray(names) || !names.length || names.some(x => typeof x !== 'string' || !x || x === '.' || x === '..' || /[\\/\r\n]/.test(x)) || new Set(names).size !== names.length) throw new Error('Invalid markdown_menus');
  return names;
}

function panelItems(config, scope, snapshot) {
  const panel = config.command_panel;
  const entries = snapshot === undefined
    ? (Array.isArray(panel) ? panel : panel?.[scope] ?? panel?.shared)
    : snapshot;
  if (!Array.isArray(entries) || entries.length > 20) throw new Error('Invalid command_panel for ' + scope);
  const seen = new Set();
  return entries.map(entry => {
    const name = typeof entry?.name === 'string' && entry.name.trim().replace(/^\/+/, '').trim();
    if (!name || /[\r\n]/.test(name) || typeof entry.description !== 'string' || seen.has(name.toLowerCase())) {
      throw new Error('Invalid or duplicate command for ' + scope);
    }
    seen.add(name.toLowerCase());
    return { name, description: entry.description };
  });
}
module.exports = { loadConfig, menuNames, panelItems };
