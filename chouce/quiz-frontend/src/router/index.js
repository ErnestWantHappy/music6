// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import LoginView from '../views/LoginView.vue'
import QuizView from '../views/QuizView.vue'
import AdminReportView from '../views/AdminReportView.vue'; // <--- 1. 导入新页面
import { useAuthStore } from '../store/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: LoginView
  },
  {
    path: '/quiz',
    name: 'Quiz',
    component: QuizView,
    meta: { requiresAuth: true }
  },
  { 
    path: '/admin/report', // 定义管理员报告页面的路径
    name: 'AdminReport',
    component: AdminReportView,
  },
  // 添加一个新的路由别名
  { 
    path: '/admin-report', // 添加一个新的路径别名
    name: 'AdminReportAlias',
    component: AdminReportView,
    alias: '/admin/report' // 设置别名
  },
  {
    path: '/:catchAll(.*)',
    redirect: '/login',
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
})

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  // 注意：这里的 requiresAuth 只针对学生登录的 quiz 页面
  // 如果 AdminReport 页面也需要认证，你可能需要更复杂的角色判断逻辑
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next({ name: 'Login' })
  } else if (to.name === 'Login' && authStore.isAuthenticated && to.path !== from.path && from.name !== 'AdminReport') {
    // 如果已登录用户尝试访问登录页，且不是从管理员页或其他特定页面跳转过来的，则导向答题页
    next({ name: 'Quiz'})
  }
  else {
    next()
  }
})

export default router