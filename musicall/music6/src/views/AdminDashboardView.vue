<script setup>
import { onMounted, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { adminApi } from '../services/api';
import { clearSession, getSession } from '../services/session';

const router = useRouter();
const session = getSession();
const loading = ref(false);
const teachers = ref([]);

const form = reactive({
  username: '',
  displayName: '',
  password: ''
});

async function loadTeachers() {
  loading.value = true;
  try {
    const data = await adminApi.listTeachers();
    teachers.value = data.teachers || [];
  } catch (error) {
    ElMessage.error(error.message || '加载教师列表失败');
  } finally {
    loading.value = false;
  }
}

async function handleCreateTeacher() {
  if (!form.username || !form.displayName || !form.password) {
    ElMessage.warning('请完整填写教师信息');
    return;
  }
  try {
    await adminApi.createTeacher(form);
    ElMessage.success('教师账号已创建');
    form.username = '';
    form.displayName = '';
    form.password = '';
    await loadTeachers();
  } catch (error) {
    ElMessage.error(error.message || '教师账号创建失败');
  }
}

function handleLogout() {
  clearSession();
  router.replace('/login');
}

onMounted(loadTeachers);
</script>

<template>
  <div class="portal-page">
    <section class="portal-shell glass-panel panel-outline">
      <header class="portal-header">
        <div>
          <p class="eyebrow">管理员后台</p>
          <h1>教师账号管理</h1>
          <p class="subtext">当前登录：{{ session?.user?.displayName || '系统管理员' }}</p>
        </div>
        <button @click="handleLogout">退出登录</button>
      </header>

      <div class="portal-grid">
        <section class="card-panel">
          <h2>新增教师账号</h2>
          <div class="form-grid">
            <label class="field">
              <span>教师账号</span>
              <el-input v-model="form.username" placeholder="例如 teacher001" />
            </label>
            <label class="field">
              <span>教师姓名</span>
              <el-input v-model="form.displayName" placeholder="请输入教师姓名" />
            </label>
            <label class="field">
              <span>初始密码</span>
              <el-input v-model="form.password" type="password" show-password placeholder="请输入初始密码" />
            </label>
          </div>
          <button class="wide-btn" @click="handleCreateTeacher">创建教师账号</button>
        </section>

        <section class="card-panel">
          <div class="section-head">
            <h2>教师账号列表</h2>
            <button :disabled="loading" @click="loadTeachers">{{ loading ? '刷新中...' : '刷新列表' }}</button>
          </div>

          <el-table :data="teachers" stripe height="420">
            <el-table-column prop="displayName" label="姓名" min-width="110" />
            <el-table-column prop="username" label="账号" min-width="140" />
            <el-table-column label="状态" min-width="90">
              <template #default="{ row }">
                <span>{{ row.status === 1 ? '启用' : '停用' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="creatorName" label="创建人" min-width="100" />
            <el-table-column prop="createdAt" label="创建时间" min-width="180" />
          </el-table>
        </section>
      </div>
    </section>
  </div>
</template>

<style scoped>
.portal-page {
  min-height: 100vh;
  padding: 22px;
  box-sizing: border-box;
}

.portal-shell {
  min-height: calc(100vh - 44px);
  padding: 24px;
  box-sizing: border-box;
}

.portal-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  margin-bottom: 20px;
}

.portal-header h1 {
  margin: 6px 0 8px;
}

.eyebrow {
  margin: 0;
  color: #4cc9f0;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-size: 0.82rem;
}

.subtext {
  margin: 0;
  color: #9bb0d3;
}

.portal-grid {
  display: grid;
  grid-template-columns: minmax(280px, 360px) minmax(0, 1fr);
  gap: 18px;
}

.card-panel {
  background: rgba(6, 11, 28, 0.55);
  border: 1px solid rgba(76, 201, 240, 0.14);
  border-radius: 18px;
  padding: 18px;
}

.card-panel h2 {
  margin: 0 0 16px;
}

.form-grid {
  display: grid;
  gap: 14px;
}

.field {
  display: grid;
  gap: 8px;
}

.field span {
  color: #9bb0d3;
}

.wide-btn {
  width: 100%;
  margin-top: 16px;
  padding: 12px 18px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
  gap: 12px;
}

@media (max-width: 960px) {
  .portal-grid {
    grid-template-columns: 1fr;
  }
}
</style>
