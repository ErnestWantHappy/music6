<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import NavTabs from './components/NavTabs.vue';
import { clearSession, getSession } from './services/session';

const route = useRoute();
const router = useRouter();
const isStudentLayout = computed(() => route.meta.layout === 'student');
const currentSession = ref(getSession());

function syncSession() {
  currentSession.value = getSession();
}

function handleStudentLogout() {
  clearSession();
  router.replace('/login');
}

onMounted(() => {
  window.addEventListener('music6-session-changed', syncSession);
});

onUnmounted(() => {
  window.removeEventListener('music6-session-changed', syncSession);
});
</script>

<template>
  <div v-if="isStudentLayout" class="app-shell">
    <header class="app-header">
      <div class="student-tools">
        <span class="student-name">{{ currentSession?.user?.displayName || '学生端' }}</span>
        <button class="logout-btn" @click="handleStudentLogout">退出登录</button>
      </div>
      <div class="title">🎵 AI 声乐私教 v5.0</div>
    </header>

    <NavTabs />

    <main class="page-body">
      <KeepAlive>
        <RouterView />
      </KeepAlive>
    </main>
  </div>
  <RouterView v-else />
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  padding: 12px 18px;
  text-align: center;
  background: rgba(15, 8, 40, 0.7);
  border-bottom: 1px solid rgba(76, 201, 240, 0.15);
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(8px);
  position: relative;
}

.title {
  font-size: 1.05rem;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.student-tools {
  position: absolute;
  right: 18px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  align-items: center;
  gap: 10px;
}

.student-name {
  color: #9bb0d3;
  font-size: 0.85rem;
}

.logout-btn {
  padding: 4px 12px;
  font-size: 0.82rem;
  margin: 0;
}

.subtitle {
  margin-top: 2px;
  font-size: 0.85rem;
  color: #8bb7ff;
}

.page-body {
  flex: 1;
  overflow: hidden;
  padding: 10px 14px 16px;
}

@media (max-width: 640px) {
  .app-header {
    padding-top: 42px;
  }

  .student-tools {
    top: 10px;
    right: 12px;
    transform: none;
  }

  .student-name {
    font-size: 0.78rem;
  }
}
</style>
