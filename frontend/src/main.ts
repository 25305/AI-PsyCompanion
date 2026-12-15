import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'

import 'element-plus/dist/index.css'
import '@/styles/variables.css'
import '@/styles/index.css'

import App from '@/App.vue'
import router from '@/router'

const app = createApp(App)

// 状态管理
app.use(createPinia())
// Element Plus 中文语言包
app.use(ElementPlus, { locale: zhCn })
// 路由（守卫已在 router/index.ts 中注册）
app.use(router)

app.mount('#app')
