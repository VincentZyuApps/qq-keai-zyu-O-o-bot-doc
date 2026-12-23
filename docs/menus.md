---
title: "📱 交互菜单演示"
aside: false
---

# 📱 QQ 指令菜单

切换**群聊**或**私聊**，查看在 QQ 输入 `/` 时的指令列表。点指令或气泡里的蓝字即可复制，有对应菜单时还会显示回复。网页不会替你发消息。

电脑上可悬停查看分类与指令的对应关系。手机上点**全部指令**展开列表，选好后自动收起。面板来自最近一次同步的快照，实际内容以 QQ 为准。

<QQBotMessage :showTabs="true" initialMenu="帮助菜单" />

<div class="tip custom-block" style="margin-top: 1.5rem; text-align: center;">
  <p class="custom-block-title" style="margin-bottom: 0.25rem;">💖 QQ 机器人菜单模板插件致谢</p>
  <p style="margin: 0; font-size: 0.95rem; line-height: 1.7;">
    本机器人在 QQ 客户端中运行的强大 Markdown 指令菜单与交互按钮，由开源插件 
    <a href="https://github.com/koishi-shangxue-plugins/koishi-shangxue-apps/tree/main/plugins/qq-markdown-button" target="_blank" rel="noopener noreferrer">
      <b>@shangxueink/koishi-plugin-qq-markdown-button</b> ↗
    </a> 驱动模板解析，特别感谢作者打造的好用的 Markdown 菜单插件！
  </p>
</div>

---

## 📋 功能分类说明

<div class="menu-function-table" tabindex="0" role="region" aria-label="功能分类与核心指令">

| 分类板块 | 主要功能涵盖 | 核心指令 |
| :--- | :--- | :--- |
| **🎮 Steam & CS2** | Steam个人状态卡、热销榜、近两周游玩、特惠新品、CS2库存与战绩 | `/steam`、`/steam.top`、`/查cs库存` |
| **📰 资讯行情** | 招行实时金价与走势图、CPP/B站漫展查询、60s早报与多平台热榜 | `/gold`、`/gold-image 7 d`、`/漫展`、`/60s.早报` |
| **🛠️ 工具与市场** | 全量免艾特指南、Koishi 插件市场检索、inspect调试、消息导出 | `/market`、`/inspect`、`/status`、`/dump-json-md` |
| **📋 帮助导览** | 全局主入口，汇聚所有模块跳转链接 | `/帮助菜单`、`/免艾特申请` |
| **🎮 Minecraft** | 成就图生成、服务器motd状态查询、玩家皮肤渲染、OpenBMCLAPI监控 | `/motd`、`/mcr`、`/mc成就图`、`/bmcl.大盘` |
| **🕊️ 光遇专区** | 每日国服任务、每日祈福签、光翼查询、Sky Shards 碎片喷发预报 | `/国服碎片`、`/光遇抽签`、`/今日光遇国服任务` |
| **🎨 绘图与整活** | BA Logo、图片对称、Otto活字印刷发音人、Fa♂哲学原声图鉴、语录图制作 | `/ba`、`/otto`、`/fa`、`/aqt`、`/左对称` |
| **🎵 点歌与音频** | 网易云/落月多模式点歌、点词，支持 SVG/Canvas/图片等多种渲染输出 | `/网易点歌svg`、`/落月点歌canvas` |
| **ℹ️ 关于bot** | 机器人背景设定、开发者信息与版本历程 | `/关于bot` |

</div>
