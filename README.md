# 🤖 可爱zyu的bot 官方站点与菜单仓库

> QQ 官方机器人 · 全量 Markdown 蓝字互动 · 游戏 / 资讯 / 工具多维互联

[![QQ Bot 直达](https://img.shields.io/badge/QQ%E6%9C%BA%E5%99%A8%E4%BA%BA-%E7%82%B9%E5%87%BB%E4%B8%80%E9%94%AE%E6%8B%89%E7%BE%A4%2F%E7%A7%81%E8%81%8A-12B7F5?style=flat-square&logo=qq&logoColor=white)](https://bot.q.qq.com/s/x0ZL0Sqm7C)
[![Node.js](https://img.shields.io/badge/node-%3E%3D18.0.0-339933?style=flat-square&logo=node.js&logoColor=white)](https://nodejs.org)
[![VitePress](https://img.shields.io/badge/VitePress-1.6.4-646CFF?style=flat-square&logo=vite&logoColor=white)](https://vitepress.dev)
[![Vue](https://img.shields.io/badge/Vue-3.5-4FC08D?style=flat-square&logo=vue.js&logoColor=white)](https://vuejs.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)
[![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-Online-success?style=flat-square&logo=githubpages&logoColor=white)](https://vincentzyuapps.github.io/qq-keai-zyu-O-o-bot-doc/)

🌐 **在线文档与交互演示**：[https://vincentzyuapps.github.io/qq-keai-zyu-O-o-bot-doc/](https://vincentzyuapps.github.io/qq-keai-zyu-O-o-bot-doc/)  
🐧 **官方机器人快速添加（一键拉群 / 发起私聊）**：[https://bot.q.qq.com/s/x0ZL0Sqm7C](https://bot.q.qq.com/s/x0ZL0Sqm7C)

---

## 📸 站点与交互预览

### 🏠 首页全局视图与功能矩阵
![首页全局视图](preview/preview.homepage.png)

### 📱 Markdown 消息预览
![仿真菜单交互](preview/preview.menu.png)

---

## 📌 项目亮点

- **[群聊与私聊指令面板](https://vincentzyuapps.github.io/qq-keai-zyu-O-o-bot-doc/menus.html)** 支持在首页和菜单页切换场景，查看 QQ 输入 `/` 后的指令列表。电脑端可悬停查看对应分类，窄屏下点「全部指令」展开。
- **点击复制与预览** 支持指令、蓝字和底部键盘。匹配到菜单时会同步更新消息气泡，网页不会替你在 QQ 发送消息。支持深色和浅色主题。
- **纯正 Git 历史演进**：`menu/` 目录完整保留了自 2026 年 6 月至今的 8 轮真实菜单升级 Commit 记录。
- **双向菜单同步**：内置 `scripts/sync-qq-markdown-message-menu.py`，支持在本地与服务器间同步菜单文件。

---

## 🧩 插件生态与开源仓库

可爱zyu的bot 所搭载的自研拓展、生态定制插件以及各类魔改 Fork 模块，均已在开源社区公开归档维护：

- 👤 个人开源主页：[@VincentZyu233 Repositories](https://github.com/VincentZyu233?tab=repositories)
- 🏢 专属应用组织：[@VincentZyuApps Repositories](https://github.com/orgs/VincentZyuApps/repositories)

> 💡 **想要查看所有插件的详细功能说明与对应代码仓库？**  
> 请点击访问在线文档的 [👉 🧩 插件生态与源码全景表](https://vincentzyuapps.github.io/qq-keai-zyu-O-o-bot-doc/plugins) 查看完整清单与双端（GitHub / Gitee）仓库直达链接。

---

## 🛠️ 本地开发与构建

```bash
# 1. 安装依赖
yarn install

# 2. 启动本地开发热重载调试
yarn docs:dev

# 3. 构建静态站点
yarn docs:build

# 4. 本地预览构建产物
yarn docs:preview
```

---

## 🔄 更新网站菜单

网站优先使用 `menu/command-panel/` 中的群聊、私聊公开快照，以及 `menu/<菜单名>/raw/` 中的消息模板。修改本地内容后执行以下命令，再一起提交原始数据与生成的 `docs/.vitepress/theme/menus-data.ts`。GitHub Pages 构建只使用仓库文件。

```bash
yarn menu:generate
yarn menu:test
yarn docs:build
```

测试需要 `uv`，可使用模拟数据运行。普通网站构建无需机器人凭证或 SSH。

> [!IMPORTANT]
> 每次使用机器人凭证访问腾讯、通过 SSH/SCP 访问内网或读取远程配置之前，必须取得仓库主人对本次范围的明确授权。写回另行确认。详见 [AGENTS.md](AGENTS.md)。

获得对应授权后，可用 `yarn menu:panel --check` 对比本地配置与腾讯，用 `yarn menu:panel --export` 刷新本地公开快照。脚本默认禁用 SSH 回退。`yarn menu:sync` 通过 SCP 拉取 Koishi 消息模板，会覆盖本地文件。各场景配置、授权参数与退出码见 [脚本说明](scripts/README.md)。

---

## 📄 开源许可

本项目遵循 [MIT 协议](./LICENSE) 开源。
