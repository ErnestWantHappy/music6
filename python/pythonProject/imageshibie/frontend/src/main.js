import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import { Plus } from '@element-plus/icons-vue'
import './style.css'
import App from './App.vue'

const app = createApp(App)
app.component('Plus', Plus)
app.use(ElementPlus)
app.mount('#app')
