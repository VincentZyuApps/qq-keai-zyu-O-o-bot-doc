<template>
  <div class="qq-chat-wrapper">
    <!-- 顶部菜单选择 Tabs -->
    <div v-if="showTabs && menuList.length" class="menu-tabs">
      <button
        v-for="m in menuList"
        :key="m.key"
        :class="['tab-btn', { active: currentMenuKey === m.key, linked: hoveredMenuKey === m.key }]"
        :aria-pressed="currentMenuKey === m.key"
        @mouseenter="hoveredMenuKey = m.key"
        @mouseleave="hoveredMenuKey = null"
        @focus="hoveredMenuKey = m.key"
        @blur="hoveredMenuKey = null"
        @click="switchMenu(m.key)"
      >
        {{ m.label }}
      </button>
    </div>

    <div ref="preview" class="qq-preview-layout">
      <QQCommandPanel
        :bot-name="botName"
        :avatar="resolvedAvatar"
        :scope="scope"
        :source="panel.source"
        :items="commands"
        :same-panel="samePanel"
        :current="currentMenuKey"
        :hovered="hoveredMenuKey"
        @hover="hoveredMenuKey = $event"
        @scope="changeScope"
        @select="handlePanelCommand"
      />

      <div class="qq-chat-stage" aria-live="polite">
        <div v-if="!currentMenuData" class="qq-empty">当前没有可预览的消息</div>
        <div v-else class="qq-message-row">
          <!-- 左侧 Bot 头像 -->
          <div class="qq-avatar-wrapper">
            <img :src="resolvedAvatar" alt="Bot Avatar" class="qq-avatar" />
          </div>

          <!-- 右侧消息主体 -->
          <div class="qq-message-content">
            <!-- 昵称与认证角标 -->
            <div class="qq-bot-header">
              <span class="qq-bot-name">{{ botName }}</span>
              <span class="qq-bot-badge" title="QQ 官方机器人">
                <svg viewBox="0 0 24 24" class="badge-icon">
                  <path fill="currentColor" d="M12 2a2 2 0 0 1 2 2c0 .74-.4 1.38-1 1.72V7h2a5 5 0 0 1 5 5v5a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3v-5a5 5 0 0 1 5-5h2V5.72A2 2 0 0 1 10 4a2 2 0 0 1 2-2m-3 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4m6 0a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z"/>
                </svg>
              </span>
            </div>

            <!-- 消息气泡卡片 -->
            <div class="qq-bubble-card">
              <div class="qq-markdown-body" @click="handleInlineClick" v-html="renderedHtml"></div>

              <!-- 底栏键盘按钮 (Keyboard) -->
              <div v-if="keyboardRows && keyboardRows.length" class="qq-keyboard">
                <div v-for="(row, rIdx) in keyboardRows" :key="rIdx" class="keyboard-row">
                  <button
                    v-for="(btn, bIdx) in row.buttons"
                    :key="bIdx"
                    class="keyboard-btn"
                    @click="handleButtonClick(btn)"
                  >
                    <span v-if="btn.action?.type === 0" class="btn-link-icon" title="外部链接">
                      <svg viewBox="0 0 24 24" class="link-svg">
                        <path fill="currentColor" d="M3.9 12c0-1.71 1.39-3.1 3.1-3.1h4V7H7c-2.76 0-5 2.24-5 5s2.24 5 5 5h4v-1.9H7c-1.71 0-3.1-1.39-3.1-3.1M8 13h8v-2H8zm9-6h-4v1.9h4c1.71 0 3.1 1.39 3.1 3.1s-1.39 3.1-3.1 3.1h-4V17h4c2.76 0 5-2.24 5-5s-2.24-5-5-5"/>
                      </svg>
                    </span>
                    <span class="btn-label">{{ btn.render_data?.label }}</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 复制成功的轻量级 Toast 提示 -->
    <transition name="toast-fade">
      <div v-if="toastVisible" class="qq-toast" role="status">
        <span class="toast-icon">📋</span>
        <span class="toast-text">{{ toastText }}</span>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onUnmounted } from 'vue'
import { withBase } from 'vitepress'
import QQCommandPanel from './QQCommandPanel.vue'
import { QQ_MARKDOWN_MESSAGE_MENUS_DATA, QQ_MARKDOWN_MESSAGE_OVERRIDES, QQ_CLIENT_COMMAND_PANELS } from '../menus-data'

const props = withDefaults(
  defineProps<{
    initialMenu?: string
    showTabs?: boolean
    botName?: string
    avatarUrl?: string
  }>(),
  {
    initialMenu: '帮助菜单',
    showTabs: true,
    botName: '可爱zyu的bot',
    avatarUrl: '/images/bot-avatar-v2.png'
  }
)

const resolvedAvatar = computed(() => withBase(props.avatarUrl))

type Scope = keyof typeof QQ_CLIENT_COMMAND_PANELS
type Command = { name: string, description: string, key: string | null }
type KeyboardButton = { action?: { type: number, data?: string }, render_data?: { label?: string } }
type Message = {
  markdown: string
  keyboard?: { keyboard?: { content?: { rows?: { buttons: KeyboardButton[] }[] } } } | null
}

const labels: Record<string, string> = {
  '帮助菜单': '📋 帮助导览', 'cs2菜单': '🎮 Steam & CS2', '资讯菜单': '📰 资讯行情',
  '工具菜单': '🛠️ 工具与市场', 'Minecraft菜单': '🎮 Minecraft', '光遇菜单': '🕊️ 光遇',
  '绘图菜单': '🎨 绘图整活', '点歌菜单': '🎵 点歌', '关于bot': 'ℹ️ 关于'
}
const scope = ref<Scope>('group')
const samePanel = JSON.stringify(QQ_CLIENT_COMMAND_PANELS.group.items) === JSON.stringify(QQ_CLIENT_COMMAND_PANELS.c2c.items)
const panel = computed(() => QQ_CLIENT_COMMAND_PANELS[scope.value])
const messages = computed<Record<string, Message>>(() => ({
  ...QQ_MARKDOWN_MESSAGE_MENUS_DATA,
  ...QQ_MARKDOWN_MESSAGE_OVERRIDES[scope.value]
}))
const commands = computed<Command[]>(() => {
  const keys = Object.keys(messages.value).filter(key => messages.value[key].markdown.trim())
  return panel.value.items.map(item => ({
    ...item,
    key: keys.find(key => key.toLowerCase() === item.name.toLowerCase()) ?? null
  }))
})
const menuList = computed(() => commands.value.flatMap(({ key }) =>
  key ? [{ key, label: labels[key] ?? key }] : []
))

function preferredMenu(previous: string) {
  const entries = menuList.value
  return entries.find(entry => entry.key === previous)?.key
    ?? entries.find(entry => entry.key === '帮助菜单')?.key
    ?? entries[0]?.key ?? ''
}

const currentMenuKey = ref(preferredMenu(props.initialMenu))
const preview = ref<HTMLElement>()
const hoveredMenuKey = ref<string | null>(null)
const toastVisible = ref(false)
const toastText = ref('')
let toastTimer: ReturnType<typeof setTimeout> | undefined

function changeScope(next: Scope) {
  scope.value = next
  currentMenuKey.value = preferredMenu(currentMenuKey.value)
  hoveredMenuKey.value = null
  toastVisible.value = false
}

function switchMenu(key: string) {
  currentMenuKey.value = key
  // 从长消息底部或折叠面板切换时，让新回复的开头保持可见。
  nextTick(() => {
    if (!preview.value) return
    const top = preview.value.getBoundingClientRect().top
    const margin = parseFloat(getComputedStyle(preview.value).scrollMarginTop)
    if (top < margin || top > window.innerHeight - 260) {
      preview.value.scrollIntoView({ block: 'start', behavior: 'instant' })
    }
  })
}

function findMatchingMenu(cmd: string): string | null {
  const clean = cmd.trim().replace(/^\//, '').trim().toLowerCase()
  const aliases: Record<string, string> = {
    help: '帮助菜单', menu: '帮助菜单', about: '关于bot', cs2: 'cs2菜单', steam: 'cs2菜单',
    mc: 'Minecraft菜单', minecraft: 'Minecraft菜单', sky: '光遇菜单', news: '资讯菜单',
    tool: '工具菜单', draw: '绘图菜单', music: '点歌菜单'
  }
  return menuList.value.find(({ key }) => key.toLowerCase() === clean || key === aliases[clean])?.key ?? null
}

async function handleCommandTrigger(cmd: string, key = findMatchingMenu(cmd)) {
  if (key) switchMenu(key)
  try {
    await navigator.clipboard.writeText(cmd)
    showToast(key ? '已切换至 ' + key + ' 并复制指令' : '已复制指令 ' + cmd)
  } catch {
    showToast('请手动复制 ' + cmd)
  }
}

function handlePanelCommand(item: Command) {
  handleCommandTrigger('/' + item.name, item.key)
}

const currentMenuData = computed(() => messages.value[currentMenuKey.value])
const keyboardRows = computed(() => currentMenuData.value?.keyboard?.keyboard?.content?.rows || [])

// 解析 QQ 官方 Markdown 并高保真渲染
const renderedHtml = computed(() => {
  if (!currentMenuData.value?.markdown) return ''
  const lines = currentMenuData.value.markdown.split('\n')
  const htmlLines: string[] = []
  let inBlockquote = false

  for (let i = 0; i < lines.length; i++) {
    let line = lines[i]

    // 标题
    if (line.startsWith('# ')) {
      if (inBlockquote) { htmlLines.push('</blockquote>'); inBlockquote = false; }
      htmlLines.push(`<h1 class="qq-h1">${parseInline(line.slice(2))}</h1>`)
      continue
    }

    // 图片 ![alt](url)
    const imgMatch = line.match(/^!\[([^\]]*)\]\(([^)]+)\)$/)
    if (imgMatch && /^https?:\/\//i.test(imgMatch[2])) {
      if (inBlockquote) { htmlLines.push('</blockquote>'); inBlockquote = false; }
      const src = escapeAttr(imgMatch[2])
      htmlLines.push(`<div class="qq-img-box"><img src="${src}" alt="${escapeAttr(imgMatch[1])}" class="qq-body-img" loading="lazy" /></div>`)
      continue
    }

    // 引用块 >
    if (line.startsWith('> ')) {
      if (!inBlockquote) {
        htmlLines.push('<blockquote class="qq-blockquote">')
        inBlockquote = true
      }
      htmlLines.push(`<p class="qq-quote-line">${parseInline(line.slice(2))}</p>`)
      continue
    } else {
      if (inBlockquote) {
        htmlLines.push('</blockquote>')
        inBlockquote = false
      }
    }

    if (!line.trim()) {
      htmlLines.push('<div class="qq-space"></div>')
      continue
    }

    htmlLines.push(`<p class="qq-p">${parseInline(line)}</p>`)
  }

  if (inBlockquote) htmlLines.push('</blockquote>')
  return htmlLines.join('\n')
})

// 只渲染菜单使用的少数标记，命令与显示文本分别转义。
function parseInline(text: string): string {
  const result: string[] = []
  let offset = 0
  for (const match of text.matchAll(/<qqbot-cmd-input\s+text="([^"]+)"\s+show="([^"]+)"\s*\/?>/g)) {
    const [tag, command, label] = match
    result.push(formatText(text.slice(offset, match.index)))
    result.push('<button type="button" class="qq-cmd-input" data-cmd="' + escapeAttr(command)
      + '" title="复制指令 ' + escapeAttr(command) + '">' + escapeHtml(label) + '</button>')
    offset = (match.index ?? 0) + tag.length
  }
  result.push(formatText(text.slice(offset)))
  return result.join('')
}

function formatText(value: string) {
  let text = escapeHtml(value).replace(/&lt;(\/?(?:del|b))&gt;/g, '<$1>').replace(/&lt;\/?p&gt;/g, '')
  // 粗体 **text**
  text = text.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  // 斜体 *text*
  text = text.replace(/(^|[^*])\*([^*]+)\*([^*]|$)/g, '$1<em>$2</em>$3')
  // 分隔符 ｜
  text = text.replace(/ ｜ /g, ' <span class="qq-divider">｜</span> ')
  return text
}

function escapeHtml(str: string): string {
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

function escapeAttr(str: string): string {
  return escapeHtml(str).replace(/"/g, '&quot;')
}

function showToast(msg: string) {
  toastText.value = msg
  toastVisible.value = true
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toastVisible.value = false
  }, 2000)
}

function handleButtonClick(btn: KeyboardButton) {
  const action = btn.action
  if (action?.type === 0 && action?.data && /^https?:\/\//i.test(action.data)) {
    // URL 跳转
    window.open(action.data, '_blank', 'noopener,noreferrer')
  } else if (action?.type === 2 && action?.data) {
    const cmd = action.data.trim()
    handleCommandTrigger(cmd)
  }
}

function handleInlineClick(e: MouseEvent) {
  const target = (e.target as HTMLElement)?.closest('.qq-cmd-input') as HTMLElement
  if (target && target.dataset.cmd) {
    const cmd = target.dataset.cmd
    handleCommandTrigger(cmd)
  }
}

onUnmounted(() => clearTimeout(toastTimer))
</script>

<style scoped>
.qq-chat-wrapper {
  container: qq-demo / inline-size;
  width: min(100%, 1040px);
  margin: 1.5rem auto;
  position: relative;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}
.qq-preview-layout {
  display: grid;
  scroll-margin-top: calc(var(--vp-nav-height, 64px) + 16px);
  grid-template-columns: minmax(390px, 45fr) minmax(0, 55fr);
  align-items: start;
  gap: 20px;
}
.qq-chat-stage, .qq-avatar-wrapper { min-width: 0; }
.qq-avatar-wrapper { flex: none; }
.qq-empty { margin: auto; padding: 24px; text-align: center; color: var(--vp-c-text-2); }
@container qq-demo (max-width: 779px) {
  .qq-preview-layout { grid-template-columns: minmax(0, 580px); justify-content: center; gap: 12px; }
  .qq-chat-wrapper .menu-tabs { display: none; }
}

/* 顶部选择 Tabs */
.menu-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
  margin-bottom: 16px;
  margin-inline: auto;
}
.tab-btn {
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  background: var(--vp-c-bg-soft);
  color: var(--vp-c-text-2);
  border: 1px solid var(--vp-c-divider);
  transition: all 0.2s ease;
}
.tab-btn:hover, .tab-btn.linked {
  border-color: #0099ff;
  color: #0099ff;
}
.tab-btn.active {
  background: #0099ff;
  color: #ffffff;
  border-color: #0099ff;
  box-shadow: 0 2px 8px rgba(0, 153, 255, 0.35);
}

/* QQ 消息预览 */
.qq-chat-stage {
  width: 100%;
  padding: 24px 20px;
  border-radius: 16px;
  background: #eef5fe;
  border: 1px solid #d9e6f7;
  box-shadow: 0 4px 20px rgba(0, 100, 255, 0.05);
  transition: background 0.3s ease, border-color 0.3s ease;
}
@media (max-width: 1279px) {
  .qq-preview-layout { scroll-margin-top: calc(var(--vp-nav-height, 64px) + 56px); }
}

/* 深色模式适配 */
:root.dark .qq-chat-stage {
  background: #23272e;
  border-color: #31363f;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
}

.qq-message-row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

/* Bot 头像 */
.qq-avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  object-fit: cover;
  flex-shrink: 0;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
}

.qq-message-content {
  flex: 1;
  min-width: 0;
}

/* 头部昵称与认证标识 */
.qq-bot-header {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}
.qq-bot-name {
  font-size: 13px;
  color: #1f2328;
  font-weight: 500;
}
:root.dark .qq-bot-name {
  color: #c9d1d9;
}
.qq-bot-badge {
  display: inline-flex;
  align-items: center;
  color: #0099ff;
}
.badge-icon {
  width: 14px;
  height: 14px;
}

/* 消息气泡主卡片 */
.qq-bubble-card {
  overflow-wrap: anywhere;
  background: #ffffff;
  border-radius: 14px;
  padding: 16px 18px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
  color: #1f2328;
  font-size: 14px;
  line-height: 1.6;
}
:root.dark .qq-bubble-card {
  background: #1b1e22;
  color: #e6edf3;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.05);
}

/* 气泡内部 Markdown 元素 */
:deep(.qq-h1) {
  font-size: 16px;
  font-weight: 700;
  margin: 0 0 10px 0;
  display: flex;
  align-items: center;
  color: inherit;
}
:deep(.qq-blockquote) {
  margin: 8px 0;
  padding: 2px 0 2px 10px;
  border-left: 3px solid #d0d7de;
  color: #57606a;
  background: transparent;
}
:root.dark .qq-markdown-body :deep(.qq-blockquote) {
  border-left-color: #485262;
  color: #b0becb;
}
.qq-markdown-body :deep(.qq-quote-line), .qq-markdown-body :deep(.qq-p) {
  margin: 4px 0;
  font-size: 14px;
  line-height: 1.65;
  color: inherit;
}
:deep(.qq-divider) {
  color: #a0aec0;
  font-size: 12px;
}
:deep(em) {
  font-style: normal;
  font-size: 12px;
  color: #64748b;
  display: inline;
}
:root.dark .qq-markdown-body :deep(em) {
  color: #94a3b8;
}

/* 蓝字指令交互样式 */
:deep(.qq-cmd-input) {
  color: #0072c0;
  cursor: pointer;
  font-size: inherit;
  line-height: inherit;
  max-width: 100%;
  overflow-wrap: anywhere;
  font-weight: 500;
  display: inline-block;
  padding: 0 2px;
  border-radius: 4px;
  transition: all 0.15s ease;
}
:root.dark .qq-markdown-body :deep(.qq-cmd-input) {
  color: #62c8ff;
}
:deep(.qq-cmd-input:hover) {
  text-decoration: underline;
  background: rgba(0, 153, 255, 0.1);
}

/* 气泡内嵌图片 */
:deep(.qq-img-box) {
  margin: 12px 0 6px 0;
  display: flex;
  justify-content: flex-start;
}
:deep(.qq-body-img) {
  max-width: min(100%, 240px);
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 底部交互键盘 (Keyboard) */
.qq-keyboard {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid #edf2f7;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
:root.dark .qq-keyboard {
  border-top-color: #2d333b;
}
.keyboard-row {
  display: flex;
  gap: 8px;
}
.keyboard-btn {
  flex: 1;
  min-width: 0;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  background: #f7fafc;
  color: #2d3748;
  border: 1px solid #e2e8f0;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  justify-content: center;
}
.keyboard-btn:hover {
  background: #edf2f7;
  border-color: #cbd5e0;
}
:root.dark .keyboard-btn {
  background: #22272e;
  color: #adbac7;
  border-color: #373e47;
}
:root.dark .keyboard-btn:hover {
  background: #2d333b;
  color: #cdd9e5;
  border-color: #444c56;
}
.btn-link-icon {
  display: inline-flex;
  align-items: center;
  margin-right: 5px;
  color: #0099ff;
}
:root.dark .btn-link-icon {
  color: #38bdf8;
}
.link-svg {
  width: 13px;
  height: 13px;
}

/* 轻量 Toast 提示 */
.qq-toast {
  position: fixed;
  left: 50%;
  translate: -50% 0;
  bottom: max(24px, env(safe-area-inset-bottom));
  width: max-content;
  max-width: 90vw;
  overflow-wrap: anywhere;
  padding: 8px 16px;
  background: rgba(0, 0, 0, 0.85);
  color: #ffffff;
  border-radius: 20px;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 6px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
  pointer-events: none;
  z-index: 50;
}
:root.dark .qq-toast {
  background: rgba(255, 255, 255, 0.9);
  color: #000000;
}
.toast-fade-enter-active, .toast-fade-leave-active {
  transition: opacity 0.25s, transform 0.25s;
}
.toast-fade-enter-from, .toast-fade-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
@container qq-demo (max-width: 480px) {
  .qq-chat-stage { padding: 14px 10px; border-radius: 12px; }
  .qq-avatar { width: 28px; height: 28px; }
  .qq-message-row { gap: 7px; }
  .qq-bubble-card { padding: 12px; }
  .keyboard-row { gap: 5px; flex-wrap: wrap; }
  .keyboard-btn { flex: 1 1 85px; padding: 7px 5px; }
}
</style>
