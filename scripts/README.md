# 🧰 QQ 机器人菜单脚本

三条脚本分别维护 QQ 客户端指令面板、Koishi Markdown 消息菜单以及网站预览数据。

```mermaid
flowchart TD
  C["config.yaml<br/>本机配置与菜单描述"] --> P["📱 客户端指令面板同步"]
  P --> T["腾讯 QQ API<br/>群聊 / 单聊指令面板"]
  C --> S["💬 Markdown 消息菜单同步"]
  L["本地 menu/ 文件"] <--> S
  S <--> K["Koishi 服务器菜单文件"]
  C --> G["🌐 生成网站预览数据"]
  L --> G
  G --> D["menus-data.ts"]
  D --> W["VitePress 交互预览"]
```

## 📱 客户端指令面板

`sync-qq-client-command-panels.py` 读取配置并查询腾讯客户端 `/` 指令面板。默认只读预览；明确加 `--apply` 后更新现有的唯一全局面板，并保存备份。群聊和单聊分别处理；Koishi 适配器可能会按自身配置重新同步群聊面板。

```bash
yarn menu:panel
yarn menu:panel --apply
```

## 💬 Markdown 消息菜单

`sync-qq-markdown-message-menu.py` 通过系统 `scp` 同步本地与 Koishi 的菜单文件。默认从服务器拉取，会覆盖本地文件；推送前应备份服务器文件。

```bash
yarn menu:sync
yarn menu:sync push
yarn menu:sync push --menu 光遇菜单
```

`yarn sync:menu` 是兼容别名。无键盘版缺失时，推送会使用普通 Markdown；拉取时无键盘版由普通 Markdown 复制生成。

## 🌐 网站预览数据

`update-qq-markdown-menu-data.cjs` 读取本地菜单及配置中的面板条目，生成 `docs/.vitepress/theme/menus-data.ts`。生成文件提交后供 GitHub Pages 构建；它反映本地配置，不实时查询腾讯。

```bash
yarn menu:generate
yarn docs:build
```

## ⚙️ 配置与依赖

安装 Node.js、Yarn、uv 和系统 OpenSSH 后运行 `yarn install`。复制 `config.example.yaml` 为 `config.yaml` 并填入本机配置；实际配置、密钥和 `backups/` 不要提交。客户端面板脚本优先读取配置中的 AppID / secret；缺失或凭据明确无效时可通过 SSH 读取指定 Koishi 适配器配置。
