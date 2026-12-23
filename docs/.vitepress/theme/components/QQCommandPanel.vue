<script setup lang="ts">
import { ref } from 'vue'

type Scope = 'group' | 'c2c'
type Command = { name: string, description: string, key: string | null }

defineProps<{
  botName: string
  avatar: string
  scope: Scope
  items: Command[]
  source: string
  samePanel: boolean
  current: string
  hovered: string | null
}>()
const emit = defineEmits<{
  (event: 'select', item: Command): void
  (event: 'scope', value: Scope): void
  (event: 'hover', key: string | null): void
}>()

const expanded = ref(false)
const trigger = ref<HTMLButtonElement>()
const scopes = [{ id: 'group', label: '群聊' }, { id: 'c2c', label: '私聊' }] as const

function closePanel() {
  if (expanded.value && trigger.value?.offsetWidth) trigger.value.focus({ preventScroll: true })
  expanded.value = false
  emit('hover', null)
}

function select(item: Command) {
  closePanel()
  emit('select', item)
}
</script>

<template>
  <div class="qq-client-panel-shell">
    <aside class="qq-session-rail" aria-label="QQ 会话栏">
      <div class="rail-clock" aria-label="最近会话">◷</div>
      <div class="rail-line" aria-hidden="true"></div>
      <div class="rail-avatars" aria-hidden="true">
        <span v-for="index in 4" :key="index" class="rail-avatar-wrap" :class="{ selected: index === 1 }">
          <img :src="avatar" alt="" class="rail-avatar" :class="`rail-avatar-${index}`" />
        </span>
      </div>
    </aside>

    <section class="qq-client-panel" aria-label="QQ 客户端指令面板" @keydown.esc="closePanel">
      <div class="panel-heading">
        <div class="bot">
          <img :src="avatar" alt="" width="28" height="28" />
          <span>{{ botName }}</span>
        </div>
        <div class="scene-toggle" role="group" aria-label="聊天场景">
          <button v-for="s in scopes" :key="s.id" type="button" :aria-pressed="s.id === scope"
            @click="emit('scope', s.id)">
            <svg v-if="s.id === 'group'" aria-hidden="true" viewBox="0 0 24 24">
              <circle cx="9" cy="8" r="3.4" /><path d="M2.5 20v-1a6.5 6.5 0 0 1 13 0v1M15 5a3.3 3.3 0 0 1 0 6.5M17 14a6 6 0 0 1 4.5 6" />
            </svg>
            <svg v-else aria-hidden="true" viewBox="0 0 24 24">
              <path d="M20.5 11.5a8.5 8.5 0 0 1-12.2 7.7L3 21l1.8-5.3A8.5 8.5 0 1 1 20.5 11.5Z" />
              <path d="M9 11.5h.1m2.9 0h.1m2.9 0h.1" />
            </svg>
            {{ s.label }}
          </button>
        </div>
      </div>

      <button v-if="items.length" ref="trigger" class="command-picker" type="button"
        :aria-expanded="expanded" @click="expanded = !expanded">
        <span>{{ current ? '/' + current : '选择指令' }}</span>
        <span class="picker-status">{{ expanded ? '收起' : '全部指令' }} · {{ items.length }}
          <svg aria-hidden="true" viewBox="0 0 16 16"><path d="m3 6 5 5 5-5" /></svg>
        </span>
      </button>

      <div v-if="items.length" class="commands" :class="{ expanded }">
        <button v-for="item in items" :key="item.name"
          type="button" class="qq-client-panel-item"
          :class="{ active: item.key === current, linked: item.key && item.key === hovered }"
          :aria-pressed="item.key ? item.key === current : undefined"
          :title="item.key ? '复制指令并预览消息' : '仅复制指令，暂无消息预览'"
          @mouseenter="emit('hover', item.key)" @mouseleave="emit('hover', null)"
          @focus="emit('hover', item.key)" @blur="emit('hover', null)"
          @click="select(item)">
          <span class="qq-client-command">/{{ item.name }}</span>
          <span class="qq-client-description">{{ item.description }}</span>
        </button>
      </div>
      <div v-else class="empty">该场景暂未配置指令</div>
      <div class="panel-footer">
        <span>{{ source === 'snapshot' ? '腾讯面板快照' : '本地配置预览' }}</span>
        <span v-if="samePanel">群聊与私聊指令相同</span>
        <span v-else>{{ items.length }} 条指令</span>
      </div>
    </section>
  </div>
</template>

<style scoped>
.qq-client-panel-shell {
  --panel: #171c20;
  --rail: #0e1418;
  --ink: #edf4f8;
  --sub: #9aaab4;
  --faint: #71818b;
  --line: #2b3439;
  --hover: #242b2f;
  --accent: #68cdfb;
  --selected: #2b3135;
  color-scheme: dark;
  position: sticky;
  top: calc(var(--vp-nav-height, 64px) + 24px);
  display: flex;
  min-width: 0;
  color: var(--ink);
  background: var(--panel);
  border: 1px solid #303a40;
  border-radius: 5px;
  overflow: hidden;
  box-shadow: 0 12px 32px rgb(0 0 0 / 25%);
}
.qq-session-rail {
  flex: 0 0 58px;
  padding: 14px 0 12px;
  background: var(--rail);
  border-right: 1px solid #20292e;
}
.rail-clock {
  display: grid;
  place-items: center;
  width: 31px;
  height: 31px;
  margin: 0 auto;
  color: #cbd5da;
  background: #1d252a;
  border-radius: 50%;
  font-size: 22px;
  line-height: 1;
}
.rail-line {
  height: 1px;
  margin: 13px 14px 10px;
  background: #293238;
}
.rail-avatars { display: grid; gap: 10px; justify-items: center; }
.rail-avatar-wrap {
  display: grid;
  place-items: center;
  width: 39px;
  height: 39px;
  border-radius: 50%;
}
.rail-avatar-wrap.selected { background: #28343a; }
.rail-avatar {
  width: 31px;
  height: 31px;
  border-radius: 50%;
  object-fit: cover;
  opacity: .95;
  box-shadow: 0 1px 5px rgb(0 0 0 / 28%);
}
.rail-avatar-2 { filter: hue-rotate(28deg) saturate(1.15); }
.rail-avatar-3 { filter: hue-rotate(82deg) saturate(.85) brightness(1.08); }
.rail-avatar-4 { filter: hue-rotate(148deg) saturate(1.1); }
.qq-client-panel {
  flex: 1 1 auto;
  min-width: 0;
  background: var(--panel);
}
.panel-heading, .bot, .scene-toggle, .scene-toggle button, .panel-footer, .picker-status {
  display: flex;
  align-items: center;
}
.panel-heading, .panel-footer {
  justify-content: space-between;
  gap: 8px;
  margin: 0;
}
.panel-heading { padding: 13px 12px 10px; border-bottom: 1px solid var(--line); }
.bot { min-width: 0; gap: 8px; color: var(--sub); font-size: 14px; }
.bot img { border-radius: 50%; flex: none; }
.bot span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
svg { width: 16px; height: 16px; stroke: currentColor; fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
button { cursor: pointer; }
button:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
.scene-toggle {
  padding: 3px;
  flex: none;
  background: #20272b;
  border-radius: 9px;
}
.scene-toggle button {
  gap: 4px;
  padding: 3px 9px;
  font-size: 13px;
  font-weight: 500;
  color: var(--sub);
  border-radius: 6px;
  line-height: 22px;
}
.scene-toggle button[aria-pressed="true"] {
  color: #d9f4ff;
  background: #303a40;
  box-shadow: 0 1px 4px rgb(0 0 0 / 12%);
}
.command-picker { display: none; }
.commands {
  margin: 5px 6px 6px;
  max-height: min(430px, 56vh);
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: #7b858b transparent;
}
.commands::-webkit-scrollbar { width: 8px; }
.commands::-webkit-scrollbar-track { background: transparent; }
.commands::-webkit-scrollbar-thumb {
  background: #7b858b;
  border: 2px solid var(--panel);
  border-radius: 8px;
}
.qq-client-panel-item {
  display: grid;
  grid-template-columns: minmax(125px, .9fr) minmax(0, 1.45fr);
  justify-content: initial;
  align-items: baseline;
  width: 100%;
  gap: 10px;
  min-height: 35px;
  padding: 5px 8px;
  color: var(--ink);
  font-size: 15px;
  line-height: 23px;
  text-align: left;
  border: 0;
  border-radius: 4px;
  transition: background-color .12s;
}
.qq-client-command { font-weight: 500; min-width: 0; overflow-wrap: anywhere; }
.qq-client-description { min-width: 0; text-align: right; color: var(--sub); font-size: 13px; overflow-wrap: anywhere; }
.qq-client-panel-item:hover, .qq-client-panel-item:focus-visible { background: var(--hover); }
.qq-client-panel-item.linked, .qq-client-panel-item.active {
  background: var(--selected);
  color: var(--ink);
}
.panel-footer { border-top: 1px solid var(--line); padding: 8px 12px 9px; color: var(--faint); font-size: 11px; line-height: 17px; }
.empty { padding: 24px 8px; color: var(--sub); text-align: center; }
@container qq-demo (max-width: 779px) {
  .qq-client-panel-shell { position: static; }
  .panel-heading { border: none; }
  .scene-toggle button { padding: 5px 9px; }
  .command-picker {
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: calc(100% - 12px);
    min-height: 44px;
    padding: 8px 12px;
    margin: 0 6px;
    background: #223945;
    border-radius: 8px;
    color: var(--accent);
    font-size: 15px;
    font-weight: 600;
    overflow-wrap: anywhere;
  }
  .picker-status { flex: none; gap: 6px; font-size: 13px; font-weight: 500; }
  .command-picker[aria-expanded="true"] svg { transform: rotate(180deg); }
  .commands:not(.expanded) { display: none; }
  .commands { max-height: min(50vh, 400px); }
  .qq-client-panel-item { min-height: 44px; }
  .panel-footer { border: none; padding: 7px 0 8px; }
}
@container qq-demo (max-width: 370px) {
  .qq-session-rail { flex-basis: 47px; }
  .rail-avatar-wrap { width: 33px; height: 33px; }
  .rail-avatar { width: 27px; height: 27px; }
  .rail-clock { width: 27px; height: 27px; font-size: 19px; }
  .qq-client-panel-item { grid-template-columns: 1fr; gap: 0; }
  .qq-client-description { text-align: left; line-height: 19px; }
  .qq-client-command { max-width: none; }
  .bot { font-size: 12px; gap: 4px; }
  .scene-toggle button { padding-inline: 7px; }
}
</style>
