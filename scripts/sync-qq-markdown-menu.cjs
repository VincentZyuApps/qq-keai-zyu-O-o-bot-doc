const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const { parseEnv, menuNames } = require('./menu-config.cjs');

// 读取 .env 配置
const envPath = path.join(__dirname, '.env');
const localEnv = parseEnv(envPath);
const env = { ...parseEnv(path.join(__dirname, '.env.example')), ...localEnv };

const REMOTE_HOST = env.REMOTE_HOST;
const REMOTE_PORT = env.REMOTE_PORT || '22';
const REMOTE_USER = env.REMOTE_USER;
const REMOTE_MENU_DIR = localEnv.REMOTE_KOISHI_DIR ? path.posix.join(localEnv.REMOTE_KOISHI_DIR, env.REMOTE_MENU_RELATIVE_DIR || 'data/qq-markdown-button-v2') : localEnv.REMOTE_MENU_DIR;
const LOCAL_MENU_DIR = path.resolve(__dirname, '..', env.LOCAL_MENU_DIR || 'menu');

// 校验必要的环境配置
if (!fs.existsSync(envPath) || !REMOTE_HOST || REMOTE_HOST === 'your-server-ip' || !REMOTE_USER || REMOTE_USER === 'your_username' || !REMOTE_MENU_DIR || REMOTE_MENU_DIR.startsWith('/path/to/')) {
  console.error('❌ 错误: 缺少必要的环境配置！');
  console.error('必须在 scripts/.env 文件中或系统环境变量中提供以下配置项：');
  if (!REMOTE_HOST) console.error('  - REMOTE_HOST (远程主机地址)');
  if (!REMOTE_USER) console.error('  - REMOTE_USER (SSH 用户名)');
  if (!REMOTE_MENU_DIR) console.error('  - REMOTE_MENU_DIR (远程 Koishi 菜单目录路径)');
  console.error('\n请复制 scripts/.env.example 为 scripts/.env 并填入实际配置后再运行。');
  process.exit(1);
}

const MENU_LIST = menuNames(env);

const isReverse = process.argv.includes('-r') || process.argv.includes('--reverse') || process.argv.includes('push');

if (isReverse) {
  console.log(`📤 [Push 模式] 开始将本地菜单推送到远程 ${REMOTE_USER}@${REMOTE_HOST}:${REMOTE_PORT}...`);
  for (const menu of MENU_LIST) {
    const localRawDir = path.join(LOCAL_MENU_DIR, menu, 'raw');
    const localMd = path.join(localRawDir, 'raw-markdown.md');
    const localNoKb = path.join(localRawDir, 'raw-without-keyboard.md');
    const localJson = path.join(localRawDir, 'raw-markdown.json');

    const remoteRawDir = `${REMOTE_MENU_DIR}/${menu}/raw`;

    if (fs.existsSync(localMd)) {
      execSync(`scp -P ${REMOTE_PORT} "${localMd}" ${REMOTE_USER}@${REMOTE_HOST}:"${remoteRawDir}/raw-markdown.md"`, { stdio: 'inherit' });
      // 同时同步无键盘版
      if (fs.existsSync(localNoKb)) {
        execSync(`scp -P ${REMOTE_PORT} "${localNoKb}" ${REMOTE_USER}@${REMOTE_HOST}:"${remoteRawDir}/raw-without-keyboard.md"`, { stdio: 'inherit' });
      } else {
        execSync(`scp -P ${REMOTE_PORT} "${localMd}" ${REMOTE_USER}@${REMOTE_HOST}:"${remoteRawDir}/raw-without-keyboard.md"`, { stdio: 'inherit' });
      }
      console.log(`✅ [${menu}] 成功推送 markdown 到远程服务器`);
    }

    if (fs.existsSync(localJson)) {
      execSync(`scp -P ${REMOTE_PORT} "${localJson}" ${REMOTE_USER}@${REMOTE_HOST}:"${remoteRawDir}/raw-markdown.json"`, { stdio: 'inherit' });
      console.log(`✅ [${menu}] 成功推送 raw-markdown.json 到远程服务器`);
    }
  }
  console.log('🎉 菜单推送完成！线上 Koishi 机器人已热生效。');
} else {
  console.log(`📥 [Pull 模式] 开始从远程主机 ${REMOTE_USER}@${REMOTE_HOST}:${REMOTE_PORT} 同步最新菜单...`);
  fs.mkdirSync(LOCAL_MENU_DIR, { recursive: true });

  for (const menu of MENU_LIST) {
    const targetDir = path.join(LOCAL_MENU_DIR, menu, 'raw');
    fs.mkdirSync(targetDir, { recursive: true });

    const remoteMd = `${REMOTE_MENU_DIR}/${menu}/raw/raw-markdown.md`;
    const remoteJson = `${REMOTE_MENU_DIR}/${menu}/raw/raw-markdown.json`;

    try {
      execSync(`scp -P ${REMOTE_PORT} ${REMOTE_USER}@${REMOTE_HOST}:"${remoteMd}" "${targetDir}/raw-markdown.md"`, { stdio: 'inherit' });
      console.log(`✅ [${menu}] 成功同步 raw-markdown.md`);
      // 保持 raw-without-keyboard.md 一致
      fs.copyFileSync(path.join(targetDir, 'raw-markdown.md'), path.join(targetDir, 'raw-without-keyboard.md'));
    } catch (err) {
      console.warn(`⚠️ [${menu}] 无法获取 raw-markdown.md: ${err.message}`);
    }

    try {
      execSync(`scp -P ${REMOTE_PORT} ${REMOTE_USER}@${REMOTE_HOST}:"${remoteJson}" "${targetDir}/raw-markdown.json"`, { stdio: 'inherit' });
      console.log(`✅ [${menu}] 成功同步 raw-markdown.json`);
    } catch (err) {
      console.warn(`⚠️ [${menu}] 无法获取 raw-markdown.json (跳过)`);
    }
  }
  console.log('🎉 菜单同步完成！已自动过滤历史备份与冗余文件。');
}
