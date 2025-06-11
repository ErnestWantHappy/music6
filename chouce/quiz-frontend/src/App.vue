<template>
  <div id="app-container">
    <el-header v-if="authStore.isAuthenticated" class="app-header">
      <div class="header-content">
        <span>你好，{{ authStore.studentName }} ({{ authStore.grade }}年级)</span>
        <el-button type="danger" @click="handleLogout" plain>退出登录</el-button>
      </div>
    </el-header>
    <el-main class="app-main">
      <router-view />
    </el-main>
  </div>
</template>

<script setup>
import { useAuthStore } from './store/auth'; // 引入 auth store
import { useRouter } from 'vue-router';

const authStore = useAuthStore();
const router = useRouter();

const handleLogout = () => {
  // 在退出前，可以考虑清理 quiz store
  // const quizStore = useQuizStore(); // 假设你已经创建了 quiz store
  // quizStore.resetQuizState();
  authStore.logout(); // authStore.logout 内部会导航到登录页
};
</script>

<style>
/* 全局样式可以放在这里或 src/assets/main.css */
body, html {
  margin: 0;
  padding: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background-color: #f4f7f9; /* 淡雅的背景色 */
  color: #333;
}

#app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  background-color: #ffffff; /* Linear App 风格的简约头部 */
  padding: 0 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  height: 60px; /* 固定头部高度 */
  border-bottom: 1px solid #e0e0e0;
}
.header-content {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
}
.header-content span {
 font-weight: 500;
}

.app-main {
  flex-grow: 1;
  padding: 20px;
  display: flex; /* 使用flex布局让子元素可以更好地居中 */
  justify-content: center; /* 水平居中 */
  align-items: flex-start; /* 垂直顶部对齐，内容多时会向下延伸 */
  /* align-items: center; 如果内容总是很少，可以垂直居中 */
}
</style>