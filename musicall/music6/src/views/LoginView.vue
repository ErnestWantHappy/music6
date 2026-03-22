<script setup>
import { reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { authApi } from '../services/api';
import { getRoleHome, saveSession } from '../services/session';

const router = useRouter();
const activeRole = ref('student');
const loading = ref(false);

const studentForm = reactive({
  gradeNo: 1,
  classNo: 1,
  studentNo: 1
});

const passwordForm = reactive({
  username: '',
  password: ''
});

const gradeOptions = Array.from({ length: 9 }, (_, index) => index + 1);
const classOptions = Array.from({ length: 15 }, (_, index) => index + 1);
const studentOptions = Array.from({ length: 100 }, (_, index) => index + 1);

async function handleSubmit() {
  loading.value = true;
  try {
    let session;
    if (activeRole.value === 'student') {
      session = await authApi.loginStudent(studentForm);
    } else {
      session = await authApi.loginStaff(passwordForm);
    }

    saveSession(session);
    ElMessage.success('登录成功');
    await router.replace(getRoleHome(session.role));
  } catch (error) {
    ElMessage.error(error.message || '登录失败');
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="login-page">
    <div class="backdrop-orb orb-left"></div>
    <div class="backdrop-orb orb-right"></div>

    <section class="login-card glass-panel panel-outline">
      <div class="hero">
        <p class="eyebrow">Music6 增量版</p>
        <h1>声乐练习与教学管理平台</h1>
        <p class="desc">学生端保持原始三关体验，教师与管理员功能从外围接入。</p>
      </div>

      <el-tabs v-model="activeRole" class="role-tabs" stretch>
        <el-tab-pane label="学生登录" name="student" />
        <el-tab-pane label="教师/管理员登录" name="staff" />
      </el-tabs>

      <div v-if="activeRole === 'student'" class="form-grid">
        <label class="field">
          <span>年级</span>
          <el-select v-model="studentForm.gradeNo" :teleported="false">
            <el-option v-for="item in gradeOptions" :key="item" :label="`${item} 年级`" :value="item" />
          </el-select>
        </label>
        <label class="field">
          <span>班级</span>
          <el-select v-model="studentForm.classNo" :teleported="false">
            <el-option v-for="item in classOptions" :key="item" :label="`${item} 班`" :value="item" />
          </el-select>
        </label>
        <label class="field">
          <span>学号</span>
          <el-select v-model="studentForm.studentNo" :teleported="false">
            <el-option v-for="item in studentOptions" :key="item" :label="`${item} 号`" :value="item" />
          </el-select>
        </label>
      </div>

      <div v-else class="form-grid">
        <label class="field">
          <span>账号</span>
          <el-input v-model="passwordForm.username" placeholder="请输入账号" />
        </label>
        <label class="field">
          <span>密码</span>
          <el-input v-model="passwordForm.password" type="password" show-password placeholder="请输入密码" />
        </label>
        <p class="hint">教师和管理员共用同一个入口，系统会根据账号自动识别身份。</p>
      </div>

      <button class="submit-btn" :disabled="loading" @click="handleSubmit">
        {{ loading ? '登录中...' : '进入系统' }}
      </button>
    </section>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  position: relative;
  overflow: hidden;
}

.backdrop-orb {
  position: absolute;
  width: 360px;
  height: 360px;
  border-radius: 50%;
  filter: blur(30px);
  opacity: 0.55;
  pointer-events: none;
}

.orb-left {
  left: -80px;
  top: 40px;
  background: radial-gradient(circle, rgba(76, 201, 240, 0.35), rgba(76, 201, 240, 0));
}

.orb-right {
  right: -120px;
  bottom: -20px;
  background: radial-gradient(circle, rgba(255, 77, 141, 0.3), rgba(255, 77, 141, 0));
}

.login-card {
  width: min(560px, 100%);
  padding: 28px;
  position: relative;
  z-index: 1;
}

.hero h1 {
  margin: 6px 0 10px;
  font-size: clamp(1.8rem, 3vw, 2.5rem);
}

.eyebrow {
  margin: 0;
  color: #4cc9f0;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  font-size: 0.82rem;
}

.desc {
  margin: 0 0 18px;
  color: #b4c4df;
  line-height: 1.6;
}

.role-tabs {
  margin-bottom: 16px;
}

.form-grid {
  display: grid;
  gap: 14px;
}

.field {
  display: grid;
  gap: 8px;
  color: #d8e7ff;
}

.field span {
  font-size: 0.92rem;
  color: #9bb0d3;
}

.submit-btn {
  margin-top: 18px;
  width: 100%;
  padding: 12px 18px;
  font-size: 1rem;
}

.hint {
  margin: 0;
  color: #ffd166;
  font-size: 0.85rem;
}

:deep(.el-tabs__item) {
  color: #cfe1ff;
}

:deep(.el-tabs__item.is-active) {
  color: #4cc9f0;
}

:deep(.el-input__wrapper) {
  background: rgba(9, 14, 34, 0.78);
  box-shadow: 0 0 0 1px rgba(76, 201, 240, 0.2) inset;
}

@media (max-width: 640px) {
  .login-card {
    padding: 20px;
  }
}
</style>
