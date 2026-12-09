<template>
  <button
    class="font-toggle-btn"
    :class="{ active: isCustomFontEnabled }"
    @click="toggleFont"
    :title="isCustomFontEnabled ? '当前：霞鹜文楷，点击切换为系统默认字体' : '当前：系统默认字体，点击切换为霞鹜文楷'"
    :aria-label="isCustomFontEnabled ? '切换到系统默认字体' : '切换到霞鹜文楷字体'"
  >
    <svg
      class="font-icon"
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        fill="currentColor"
        d="M4 5h16a1 1 0 0 1 1 1v3h-2V7H5v10h6v2H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Zm14.62 5.94a1 1 0 0 1 .94.66l2.7 8.1a1 1 0 0 1-1.9.64l-.53-1.6h-3.16l-.53 1.6a1 1 0 1 1-1.9-.63l2.7-8.1a1 1 0 0 1 .94-.67h.24Zm-1.24 5.8h1.92l-.96-2.88-.96 2.88ZM3 9h6v2H7.5v4H9v2H3v-2h1.5v-4H3V9Z"
      />
    </svg>
    <span class="font-toggle-label">{{ isCustomFontEnabled ? '霞鹜' : '默认' }}</span>
  </button>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'

const isCustomFontEnabled = ref(true)

const toggleFont = () => {
  isCustomFontEnabled.value = !isCustomFontEnabled.value
}

const updateFontClass = () => {
  const html = document.documentElement
  if (isCustomFontEnabled.value) {
    html.dataset.font = 'lxgw'
  } else {
    delete html.dataset.font
  }
}

watch(isCustomFontEnabled, () => {
  updateFontClass()
  localStorage.setItem('vitepress-font-preference', isCustomFontEnabled.value ? 'custom' : 'system')
})

onMounted(() => {
  const savedPreference = localStorage.getItem('vitepress-font-preference')
  isCustomFontEnabled.value = savedPreference !== 'system'
  updateFontClass()
})
</script>

<style scoped>
.font-toggle-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 32px;
  padding: 0 8px;
  margin-left: 8px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  background: var(--vp-c-bg-soft);
  color: var(--vp-c-text-2);
  cursor: pointer;
  transition: all 0.25s ease;
}

.font-toggle-btn:hover {
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg-mute);
  border-color: var(--vp-c-brand-1);
}

.font-toggle-btn.active {
  color: var(--vp-c-brand-1);
  border-color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft);
}

.font-icon {
  transition: transform 0.25s ease;
}

.font-toggle-btn:hover .font-icon {
  transform: scale(1.1);
}

.font-toggle-label {
  font-size: 12px;
  font-weight: 500;
  line-height: 1;
}

@media (max-width: 768px) {
  .font-toggle-label {
    display: none;
  }

  .font-toggle-btn {
    padding: 0 6px;
  }
}
</style>
