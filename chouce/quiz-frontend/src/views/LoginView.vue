<template>
    <div class="login-container">
      <el-card class="login-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <h2>信息科技答题系统</h2>
          </div>
        </template>
        <el-form @submit.prevent="handleLogin" label-position="top">
          <el-form-item label="学生账号" :error="accountError" class="form-item-responsive">
            <el-input
              v-model="accountNumberInput"
              placeholder="请输入你的学生账号"
              size="large"
              clearable
              :prefix-icon="UserIcon"
            />
          </el-form-item>
          <el-form-item v-if="apiError" class="form-item-responsive">
            <el-alert :title="apiError" type="error" show-icon :closable="false" />
          </el-form-item>
          <el-form-item class="form-item-responsive">
            <el-button
              type="primary"
              @click="handleLogin"
              :loading="isLoading"
              size="large"
              class="login-button"
              native-type="submit"
            >
              登录
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </template>
  
  <script setup>
  import { ref } from 'vue';
  import { useAuthStore } from '../store/auth';
  import { User as UserIcon } from '@element-plus/icons-vue'; // 引入图标
  
  const accountNumberInput = ref('');
  const authStore = useAuthStore();
  const isLoading = ref(false);
  const apiError = ref(''); // 用于显示API返回的错误信息
  const accountError = ref(''); // 用于显示账号格式的本地校验错误
  
  const validateAccount = () => {
    if (!accountNumberInput.value.trim()) {
      accountError.value = '学生账号不能为空';
      return false;
    }
    // 你可以在这里添加更复杂的账号格式校验，例如长度或字符类型
    accountError.value = '';
    return true;
  };
  
  const handleLogin = async () => {
    if (!validateAccount()) {
      return;
    }
    isLoading.value = true;
    apiError.value = ''; // 清除之前的API错误
    const result = await authStore.login(accountNumberInput.value);
    isLoading.value = false;
  
    if (!result.success) {
      apiError.value = result.message || '登录失败，请检查账号或联系管理员。';
    }
    // 登录成功会自动跳转，由 authStore 中的 router.push 实现
  };
  </script>
  
  <style scoped>
  .login-container {
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: calc(100vh - 100px); /* 减去可能的头部和底部空间 */
    padding: 20px;
    box-sizing: border-box; /* 确保 padding 不会使元素超出容器 */
  }
  
  .login-card {
    width: 100%;
    max-width: 400px; /* 限制最大宽度 */
    border-radius: 8px; /* 轻微圆角 */
    transition: box-shadow 0.3s ease-in-out, transform 0.3s ease-in-out; /* 平滑过渡 */
  }
  
  .login-card:hover {
    box-shadow: 0 8px 16px rgba(0,0,0,0.1); /* 悬停时的阴影效果 */
    /* transform: translateY(-2px); */ /* 轻微上浮效果 */
  }
  
  
  .card-header {
    text-align: center;
  }
  .card-header h2 {
    margin: 0;
    font-size: 1.5em;
    color: #303133; /* Element Plus 主文字颜色 */
  }
  
  .login-button {
    width: 100%;
    transition: background-color 0.3s ease, transform 0.2s ease; /* 平滑过渡 */
  }
  .login-button:hover {
    /* Element Plus 按钮自带 hover 效果，这里可以增强 */
    transform: scale(1.02); /* 轻微放大 */
  }
  
  /* 使表单项在小屏幕上表现更好 */
  .form-item-responsive {
    margin-bottom: 20px; /* 增加表单项之间的间距 */
  }
  
  /* Element Plus 输入框和按钮通常有自己的响应式处理，但我们可以确保容器的宽度 */
  :deep(.el-input__inner), :deep(.el-button) {
    font-size: 16px; /* 调整字体大小使移动端更易读 */
  }
  </style>