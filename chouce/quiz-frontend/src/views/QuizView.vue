<template>
    <div class="quiz-container">
      <el-card v-if="!pageLoading && quizStore.currentQuestion" class="quiz-card" shadow="hover">
        <template #header>
          <div class="quiz-header">
            <span>题目 {{ quizStore.currentQuestionDisplayIndex }} / {{ quizStore.totalQuestionsInSet }}</span>
            <el-tag :type="quizStore.setType === 'WRONG' ? 'warning' : 'success'" effect="dark">
              {{ quizStore.setType === 'WRONG' ? '错题回顾' : '综合练习' }}
            </el-tag>
          </div>
        </template>
  
        <div class="question-content animate-fade-in">
          <p class="question-text">{{ quizStore.questionText }}</p>
          <el-radio-group v-model="selectedAnswer" class="options-group" :disabled="quizStore.showFeedback"> <el-radio
              v-for="option in quizStore.options"
              :key="option.label"
              :label="option.label"
              border
              class="option-item"
            >
              {{ option.label }}. {{ option.text }}
            </el-radio>
          </el-radio-group>
  
          <div v-if="quizStore.showFeedback" :class="['feedback-message', quizStore.lastAnswerFeedback.isCorrect ? 'correct' : 'incorrect']" class="animate-fade-in">
            <el-icon v-if="quizStore.lastAnswerFeedback.isCorrect"><CircleCheckFilled /></el-icon>
            <el-icon v-else><CircleCloseFilled /></el-icon>
            {{ quizStore.lastAnswerFeedback.message }}
          </div>
  
          <el-button
            type="primary"
            @click="handleButtonClick"
            :loading="quizStore.isLoading"
            :disabled="!selectedAnswer && !quizStore.showFeedback"  class="submit-button"
            size="large"
          >
            {{ quizStore.showFeedback ? (quizStore.isSetComplete && !quizStore.nextQuestionData ? '查看最终结果' : '下一题') : '提交答案' }}
          </el-button>
        </div>
      </el-card>
  
      <el-card v-else-if="!pageLoading && (!quizStore.currentQuestion || quizStore.isSetComplete) && authStore.isAuthenticated" class="quiz-card completion-card" shadow="hover">
         <el-result
          :icon="completionData.icon"
          :title="completionData.title"
          :sub-title="completionData.subTitle"
        >
          <template #extra>
            <el-button type="primary" @click="startNewSession" :loading="isStartingNewSession">
              {{ initialLoadMessage ? '开始新练习' : (quizStore.isSetComplete ? '已完成，开始新练习' : '开始练习') }}
            </el-button>
          </template>
        </el-result>
      </el-card>
  
       <el-card v-else-if="pageLoading" class="quiz-card" shadow="hover">
         <el-skeleton :rows="6" animated />
       </el-card>
  
       <div v-else-if="!authStore.isAuthenticated" class="not-authenticated-message">
          <el-empty description="请先登录开始答题。">
              <el-button type="primary" @click="goToLogin">去登录</el-button>
          </el-empty>
      </div>
    </div>
  </template>
  
  <script setup>
  import { ref, onMounted, computed, watch } from 'vue';
  import { useAuthStore } from '../store/auth';
  import { useQuizStore } from '../store/quiz';
  import { ElMessage, ElSkeleton, ElEmpty, ElResult, ElIcon, ElRadioGroup, ElRadio, ElButton, ElCard, ElTag } from 'element-plus';
  import { CircleCheckFilled, CircleCloseFilled } from '@element-plus/icons-vue';
  import router from '../router';
  
  const authStore = useAuthStore();
  const quizStore = useQuizStore();
  const selectedAnswer = ref(null);
  // feedback 的显示状态现在完全由 quizStore.showFeedback 和 quizStore.lastAnswerFeedback 控制
  
  const pageLoading = ref(true);
  const isStartingNewSession = ref(false);
  const initialLoadMessage = ref('');
  
  const completionData = computed(() => {
      if (initialLoadMessage.value) {
          return {
              icon: 'success', // 或者 'info'
              title: '提示信息',
              subTitle: initialLoadMessage.value
          };
      }
      // isSetComplete 标记题目集是否已到末尾，currentQuestion 为 null 表示当前没有题目可显示（可能是因为已完成，或初始就没有）
      if (quizStore.isSetComplete && !quizStore.currentQuestion) {
          return {
              icon: 'success',
              title: '练习完成！',
              subTitle: `${authStore.studentName || '同学'}，你已完成本轮所有题目！`
          };
      }
      // 如果没有当前题目，也没有初始消息（例如，用户首次进入，等待点击“开始练习”）
      if (!quizStore.currentQuestion && !initialLoadMessage.value) {
           return {
              icon: 'info',
              title: '准备开始',
              subTitle: `${authStore.studentName || '同学'}，点击下方按钮开始你的练习吧！`
          };
      }
      return { icon: '', title: '', subTitle: '' }; // 默认情况，当有题目时，这个 el-result 不会显示
  });
  
  
  onMounted(async () => {
    pageLoading.value = true;
    initialLoadMessage.value = ''; // 重置
    selectedAnswer.value = null; // 确保初始选项为空
  
    if (authStore.isAuthenticated) {
      // 场景1: quizStore 中有题目，并且没有显示中的反馈 -> 直接显示题目
      if (quizStore.currentQuestion && !quizStore.showFeedback) {
        console.log("QuizView.vue onMounted: store已有题目且无反馈，直接显示。");
        pageLoading.value = false;
        return;
      }
      // 场景2: quizStore 中有题目，并且有显示中的反馈 (例如刷新了页面) -> 直接显示题目和反馈
      if (quizStore.currentQuestion && quizStore.showFeedback) {
          console.log("QuizView.vue onMounted: store已有题目且有反馈，直接显示。");
          pageLoading.value = false;
          return;
      }
      // 场景3: store中没有题目 (例如首次加载，或刷新时 store 状态丢失) -> 尝试恢复会话
      console.log("QuizView.vue onMounted: 用户已认证但quizStore无题目/需恢复，尝试恢复会话...");
      const result = await authStore.login(authStore.accountNumber, true); // true 表示是会话恢复
  
      if (result.success) {
          if (result.data && result.data.message && !result.data.question) {
              initialLoadMessage.value = result.data.message; // 例如 "太棒了！没有题目"
              console.log("QuizView.vue onMounted: 后端返回消息 - " + result.data.message);
          } else if (result.data && result.data.question) {
              console.log("QuizView.vue onMounted: 会话恢复成功，获取到题目。");
          }
      } else {
        ElMessage.error(result.message || '无法恢复答题会话，请重新登录。');
        // authStore.login 内部会在失败时调用 logout，自动导航到登录页
      }
    } else {
      console.log("QuizView.vue onMounted: 用户未认证，导航到登录页。");
      router.push('/login');
    }
    pageLoading.value = false;
  });
  
  // 监听 currentQuestion 的变化，如果题目变了（不是变成null），清空选项
  watch(() => quizStore.currentQuestion, (newQuestion, oldQuestion) => {
    if (newQuestion && newQuestion !== oldQuestion) { // 确保是题目切换，而不是从有到无
      console.log("QuizView.vue watcher: currentQuestion 实际切换，清空选项。");
      selectedAnswer.value = null;
    }
  }, { deep: true }); // 使用 deep watch 以防题目对象内部变化
  
  
  const handleButtonClick = async () => {
    if (quizStore.showFeedback) {
      // 当前是“下一题”或“查看最终结果”状态
      if (quizStore.moveToNextQuestion()) { // 尝试移动到下一题
          // selectedAnswer 已在 watch 中处理
          console.log("QuizView.vue handleButtonClick: 已移至下一题。");
      } else {
          // moveToNextQuestion 返回 false，表示题目集已完成，没有更多题目了
          console.log("QuizView.vue handleButtonClick: 题目集已完成 (moveToNextQuestion 返回 false)。");
          // 界面会自动更新，因为 quizStore.currentQuestion 会是 null，quizStore.isSetComplete 是 true
      }
    } else {
      // 当前是“提交答案”状态
      if (!selectedAnswer.value) {
        ElMessage.warning('请选择一个答案！');
        return;
      }
      await quizStore.submitAnswer(selectedAnswer.value);
      // submitAnswer 后，quizStore.showFeedback 会变为 true
      // quizStore.lastAnswerFeedback 会被填充
      // quizStore.nextQuestionData 会被填充 (如果还有下一题)
      // quizStore.isSetComplete 会被更新
    }
  };
  
  const startNewSession = async () => {
    isStartingNewSession.value = true;
    pageLoading.value = true;
    initialLoadMessage.value = '';
    selectedAnswer.value = null; 
    console.log("QuizView.vue startNewSession: 用户点击开始新练习。");
    
    const result = await authStore.login(authStore.accountNumber, false); // false 表示非会话恢复，会重置quizStore
    
    if (result.success) {
        if (result.data && result.data.message && !result.data.question) {
            initialLoadMessage.value = result.data.message;
            console.log("QuizView.vue startNewSession: 后端返回消息 - " + result.data.message);
        } else if (result.data && result.data.question) {
            console.log("QuizView.vue startNewSession: 新练习题目获取成功。");
        }
    } else {
      ElMessage.error(result.message || '开始新练习失败，请稍后再试。');
    }
    isStartingNewSession.value = false;
    pageLoading.value = false;
  };
  
  const goToLogin = () => {
      router.push('/login');
  };
  
  </script>
  
  <style scoped>
  .quiz-container {
    width: 100%;
    max-width: 800px; /* 答题卡片的最大宽度 */
    margin: 20px auto; /* 水平居中并增加上下边距 */
    padding: 0 15px; /* 左右内边距，防止内容贴边 */
    box-sizing: border-box;
  }
  
  .quiz-card {
    border-radius: 8px;
    transition: box-shadow 0.3s ease-in-out;
    margin-bottom: 20px; /* 卡片间距 */
  }
  .quiz-card:hover {
    box-shadow: 0 8px 16px rgba(0,0,0,0.05);
  }
  
  .quiz-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.9em;
    color: #606266;
  }
  
  .question-content {
    padding: 10px 0;
  }
  
  .question-text {
    font-size: 1.2em;
    color: #303133;
    margin-bottom: 25px;
    line-height: 1.6;
    font-weight: 500;
  }
  
  .options-group {
  display: flex;
  flex-direction: column;
  width: 100%;
  align-items: stretch; /* 新增 */
}

.option-item {
  width: 100%;
  margin-bottom: 15px !important;
  margin-left: 0px !important;
  border-radius: 6px;
  transition: border-color 0.3s ease, box-shadow 0.3s ease;
  box-sizing: border-box;
}

/* 新增的关键样式 */
:deep(.el-radio) {
  display: flex !important;
  width: 100%;
}
:deep(.el-radio__input) {
  flex-shrink: 0;
}
:deep(.el-radio__label) {
  flex: 1;
  display: block;
  width: 100%;
  white-space: normal;
  line-height: 1.5;
  padding: 10px 0;
}
  .option-item:hover {
    border-color: var(--el-color-primary-light-3);
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  }
  
  :deep(.el-radio__label) {
      white-space: normal;
      line-height: 1.5;
      padding: 10px 0;
  }
  :deep(.el-radio.is-bordered) {
      padding-left: 15px;
      padding-right: 15px;
  }
  
  
  .feedback-message {
    margin-top: 20px;
    padding: 10px 15px;
    border-radius: 4px;
    font-weight: bold;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .feedback-message.correct {
    background-color: #f0f9eb;
    color: #67c23a;
    border: 1px solid #e1f3d8;
  }
  .feedback-message.incorrect {
    background-color: #fef0f0;
    color: #f56c6c;
    border: 1px solid #fde2e2;
  }
  
  .submit-button {
    margin-top: 25px;
    width: 100%;
    min-height: 40px;
    transition: background-color 0.3s ease, transform 0.2s ease;
  }
  .submit-button:hover {
    transform: scale(1.02);
  }
  
  .completion-card {
    text-align: center;
  }
  .not-authenticated-message {
      margin-top: 50px;
      text-align: center;
  }
  
  .animate-fade-in {
    animation: fadeIn 0.5s ease-out;
  }
  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
  }
  
  @media (max-width: 600px) {
    /* .quiz-card { } */
    .question-text {
      font-size: 1.1em;
    }
    :deep(.el-radio__label) {
      font-size: 0.95em;
    }
  }
  </style>