import { h } from 'vue'
import DefaultTheme from 'vitepress/theme'
import {
  InjectionKey,
  LayoutMode,
  NolebaseEnhancedReadabilitiesMenu,
  NolebaseEnhancedReadabilitiesScreenMenu,
  SpotlightStyle,
  type Options,
} from '@nolebase/vitepress-plugin-enhanced-readabilities/client'
import '@nolebase/vitepress-plugin-enhanced-readabilities/client/style.css'
import '@free-fonts/lxgw-wenkai/lxgw-wenkai.css'
import '@fontsource-variable/jetbrains-mono'
import QQBotMessage from './components/QQBotMessage.vue'
import FontToggle from './components/FontToggle.vue'
import './custom.css'

export default {
  extends: DefaultTheme,
  Layout: () => {
    return h(DefaultTheme.Layout, null, {
      'nav-bar-content-after': () => [
        h('div', { class: 'nav-font-slot' }, [h(FontToggle)]),
        h(NolebaseEnhancedReadabilitiesMenu)
      ],
      'nav-screen-content-after': () => h(NolebaseEnhancedReadabilitiesScreenMenu),
    })
  },
  enhanceApp({ app }) {
    app.component('QQBotMessage', QQBotMessage)
    app.provide<Options>(InjectionKey, {
      layoutSwitch: {
        defaultMode: LayoutMode.FullWidth,
      },
      spotlight: {
        defaultToggle: true,
        defaultStyle: SpotlightStyle.Aside,
      },
    })
  }
}
