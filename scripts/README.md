# 🧰 QQ 机器人菜单脚本

QQ 客户端输入 `/` 显示的指令面板和机器人发出的 Markdown 消息来自两个地方。前者由腾讯管理，后者由 Koishi 的菜单插件提供。网站把同名指令和回复关联起来。

> [!IMPORTANT]
> 遵守 [AGENTS.md](../AGENTS.md)。每次读取机器人凭证、访问腾讯或通过 SSH/SCP 访问内网，先取得 VincentZyu233 对本次来源、场景和操作的明确同意。只读授权不含写回。仅获本机凭证授权时禁止添加 `--allow-ssh`。网站发布、预览和测试无需远程同步。

## 🌐 使用仓库数据更新网站

安装 Node.js、Yarn 并执行 `yarn install`。运行脚本测试还需安装 uv。以下操作不会连接腾讯或 Koishi 服务器。

```bash
yarn menu:generate
yarn menu:test
yarn docs:build
```

- 生成器分别查找 `menu/command-panel/group.json` 和 `c2c.json`。只有对应快照缺失时才回退到 YAML。空数组会显示空面板，损坏或重复的条目会报错。
- `markdown_menus` 列出可预览的菜单目录。每个目录的 `raw/raw-markdown.md` 和 `raw/raw-markdown.json` 提供公共正文和键盘。可把任一文件放入同级 `group/` 或 `c2c/` 目录单独覆盖，另一份继续使用公共版本。
- 切换场景时，优先保留当前菜单，其次选择帮助菜单或第一条有回复的指令。没有匹配回复的指令仍可复制。面板下方的相同提示只比较两端的名称、描述和顺序。
- 检查并提交公开数据和生成的 `docs/.vitepress/theme/menus-data.ts`。GitHub Pages 构建读取这个文件，不会自动查询腾讯。

## ⚙️ 配置群聊与私聊

公开示例在 [config.example.yaml](config.example.yaml)。需要本机配置时复制为 `scripts/config.yaml`，只填写本次授权需要的配置。顶层同名字段整体覆盖示例，连接信息和凭证仅取本机文件。不要提交本机文件、密钥或 `backups/`。

```yaml
command_panel:
  shared:
    - name: 帮助菜单
      description: 查看功能
  group: null
  c2c:
    - name: 关于bot
      description: 查看介绍
```

上述配置中，群聊继承 `shared`，私聊只显示「关于bot」。省略场景或填 `null` 均继承公共列表，`[]` 表示该场景没有指令。旧版直接写成 `command_panel` 数组仍适用两个场景。

## 📱 核对腾讯面板

以下命令均会请求腾讯 API，仅在本次获授权后执行。默认使用本机 `qq.app_id` 和 `qq.secret`。如另获 SSH 授权，可配置 `remote` 与 `qq.adapter_instance` 并显式添加 `--allow-ssh`，允许本机凭证缺失或明确鉴权失败时通过 SSH 读取指定的 Koishi 适配器配置。

| 命令 | 作用 |
| --- | --- |
| `yarn menu:panel` | 只读比较本地配置和腾讯两个场景，并单列群聊与私聊差异 |
| `yarn menu:panel --scope group --check` | 仅检查群聊，私聊用 `--scope c2c`，默认 `both` |
| `yarn menu:panel --export` | 按线上顺序把指令名称和描述写入本地对应的公开快照 |
| `yarn menu:panel --check --export` | 同时导出并按差异返回退出码，导出后仍需运行 `yarn menu:generate` |

比较方向为本地 YAML → 腾讯，`+` 表示线上多出，`-` 表示线上缺少，`~` 表示描述不同，`↕` 表示共有指令顺序变化。退出码 `0` 表示执行成功，`1` 表示开启 `--check` 且线上与对应的本地配置有差异，`2` 表示参数、配置或访问失败。两个场景彼此不同不会单独触发 `1`。

每个选定场景都必须有且仅有一个全局面板。只读操作不会修改腾讯。单独获得写回授权后，`yarn menu:panel --scope group --apply` 会先在 `scripts/backups/` 备份，再更新已有同名指令的描述并回读校验。它不增删或重排指令，不能与 `--check`、`--export` 同用。适配器重启时可能按自身配置重新同步群聊面板。

## 💬 同步 Koishi 消息模板

需系统 OpenSSH 和本次对应的 SCP 授权。同步范围是公共 `raw/` 目录，不包含网站的分场景覆盖。拉取会覆盖本地文件，推送前先备份远端。

```bash
# 只拉取一个菜单。省略 --menu 将拉取全部菜单
yarn menu:sync pull --menu 光遇菜单

# 另获写入授权后，只推送一个菜单
yarn menu:sync push --menu 光遇菜单
```

`yarn sync:menu` 是兼容别名。默认方向为拉取。拉取时由普通 Markdown 复制生成无键盘版，推送时缺少无键盘版则使用普通 Markdown。
