import { createApp } from 'vue'
import './style.css'
import App from './App.vue'
import router from './router'

// --- 新增代码 ---
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
// ----------------

const app = createApp(App)

app.use(router)

// --- 新增代码 ---
app.use(ElementPlus)
// ----------------

app.mount('#app')