import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:5010',
        changeOrigin: true
      },
      '/uploads': {
        target: 'http://localhost:5010',
        changeOrigin: true
      }
    }
  },
  
  // ★★★ 核心修改在这里 ★★★
  // 将 base 设置为 './'，表示资源路径是相对于 index.html 的
  base: './', 
})
