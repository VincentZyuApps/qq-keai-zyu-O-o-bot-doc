const fs = require('fs');
const path = require('path');

function parseEnv(file) {
  if (!fs.existsSync(file)) return {};
  const result = {};
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;
    const match = /^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/.exec(trimmed);
    if (!match) throw new Error(`Invalid dotenv entry in ${path.basename(file)}`);
    let value = match[2].trim();
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) value = value.slice(1, -1);
    result[match[1]] = value;
  }
  return result;
}

function loadConfig() {
  return { ...parseEnv(path.join(__dirname, '.env.example')), ...parseEnv(path.join(__dirname, '.env')) };
}

function menuNames(env) {
  const names = (env.QQ_MENU_NAMES || '').split(',').map(x => x.trim()).filter(Boolean);
  if (!names.length || new Set(names).size !== names.length || names.some(x => x === '.' || x === '..' || /[\\/\r\n]/.test(x))) throw new Error('Invalid QQ_MENU_NAMES');
  return names;
}

function panelItems(env) {
  const indices = Object.keys(env).map(k => /^QQ_PANEL_(\d+)_(?:NAME|DESC)$/.exec(k)).filter(Boolean).map(m => Number(m[1]));
  const count = Math.max(0, ...indices);
  if (count > 20) throw new Error('Too many panel items');
  return Array.from({ length: count }, (_, i) => {
    const name = env[`QQ_PANEL_${i + 1}_NAME`];
    const description = env[`QQ_PANEL_${i + 1}_DESC`];
    if (!name || description === undefined) throw new Error(`Incomplete panel item ${i + 1}`);
    return { name, description };
  });
}
module.exports = { loadConfig, menuNames, panelItems, parseEnv };
