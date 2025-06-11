// src/store/quiz.js
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import apiClient from '../services/apiClient'
import { useAuthStore } from './auth'

export const useQuizStore = defineStore('quiz', () => {
  // State
  const currentQuestion = ref(null)
  const nextQuestionData = ref(null) // <--- New: Store next question data separately
  const totalQuestionsInSet = ref(0)
  const currentQuestionDisplayIndex = ref(0)
  const setType = ref('')
  const isLoading = ref(false)
  const lastAnswerFeedback = ref({ // This will now hold the feedback until explicitly cleared or moved next
    isCorrect: null,
    correctAnswerLabel: '', // Store the correct answer label e.g., 'A'
    message: '' // Full feedback message string
  })
  const isSetComplete = ref(false); // <--- New: Explicitly track if set is complete

  // Getters
  const questionText = computed(() => currentQuestion.value?.QuestionText || '')
  const options = computed(() => {
    if (!currentQuestion.value) return []
    return [
      { label: 'A', text: currentQuestion.value.OptionA },
      { label: 'B', text: currentQuestion.value.OptionB },
      { label: 'C', text: currentQuestion.value.OptionC },
      { label: 'D', text: currentQuestion.value.OptionD },
    ]
  })
  const showFeedback = computed(() => !!lastAnswerFeedback.value.message); // Helper to know if feedback should be shown

  // Actions
  function setInitialQuizData(loginData) {
    resetQuizState(); // Always reset before setting new data
    if (loginData.question) {
      currentQuestion.value = loginData.question
      totalQuestionsInSet.value = loginData.totalQuestionsInSet
      currentQuestionDisplayIndex.value = loginData.currentQuestionIndex + 1 // API is 0-indexed
      setType.value = loginData.setType
      isSetComplete.value = false; // New set is not complete
      nextQuestionData.value = null; // Clear any previous next question
    } else {
      // No questions available from login (e.g., all completed or no questions for grade)
      isSetComplete.value = true; // Mark as complete if no questions
    }
  }

  async function submitAnswer(selectedAnswerLabel) {
    isLoading.value = true
    lastAnswerFeedback.value = { isCorrect: null, correctAnswerLabel: '', message: '' }; // Clear previous feedback immediately
    nextQuestionData.value = null; // Clear previous next question data
    isSetComplete.value = false; // Reset completion status for this action

    const authStore = useAuthStore()
    if (!authStore.isAuthenticated || !currentQuestion.value) {
      isLoading.value = false
      return { success: false, message: '用户未登录或没有当前题目' }
    }

    try {
      const response = await apiClient.post('/answer', {
        accountNumber: authStore.accountNumber,
        questionId: currentQuestion.value.QuestionID,
        answer: selectedAnswerLabel,
      })
      const data = response.data

      lastAnswerFeedback.value.isCorrect = data.isCorrect
      lastAnswerFeedback.value.correctAnswerLabel = data.correctAnswer // Backend returns the label 'A', 'B', etc.
      
      const correctAnswerOption = options.value.find(opt => opt.label === data.correctAnswer);
      const correctAnswerTextFull = correctAnswerOption 
          ? `${data.correctAnswer}. ${correctAnswerOption.text}` 
          : data.correctAnswer;

      if (data.isCorrect) {
        lastAnswerFeedback.value.message = '回答正确！';
      } else {
        lastAnswerFeedback.value.message = `回答错误。正确答案是：${correctAnswerTextFull}`;
      }
      
      if (data.isSetComplete) {
        isSetComplete.value = true;
        nextQuestionData.value = null; // No next question
      } else if (data.nextQuestion) {
        nextQuestionData.value = data.nextQuestion; // Store next question but don't display yet
        isSetComplete.value = false;
      } else {
        // Should not happen if isSetComplete is false, but as a fallback:
        isSetComplete.value = true; 
        nextQuestionData.value = null;
      }
      isLoading.value = false
      return { success: true, data: data }

    } catch (error) {
      isLoading.value = false
      console.error('提交答案API请求错误:', error.response ? error.response.data : error.message)
      lastAnswerFeedback.value = { isCorrect: false, correctAnswerLabel: '', message: error.response?.data?.error || '提交答案服务发生错误' }
      return { success: false, message: error.response?.data?.error || '提交答案服务发生错误' }
    }
  }

  function moveToNextQuestion() {
    if (isSetComplete.value && !nextQuestionData.value) { // If explicitly complete and no next data
        currentQuestion.value = null; // Truly end of set
        return false; // No next question to move to
    }
    
    if (nextQuestionData.value) {
      currentQuestion.value = nextQuestionData.value;
      currentQuestionDisplayIndex.value += 1;
      nextQuestionData.value = null; // Clear it after use
      lastAnswerFeedback.value = { isCorrect: null, correctAnswerLabel: '', message: '' }; // Clear feedback
      
      return true; // Moved to next question
    }
    // If isSetComplete was true, but somehow nextQuestionData was not null (shouldn't happen with current logic)
    // or if nextQuestionData is null but set is not marked complete (also shouldn't happen)
    currentQuestion.value = null; // Fallback to end of set
    isSetComplete.value = true; // Ensure it's marked complete
    return false;
  }
  
  function resetQuizState() {
    currentQuestion.value = null
    nextQuestionData.value = null;
    totalQuestionsInSet.value = 0
    currentQuestionDisplayIndex.value = 0
    setType.value = ''
    isLoading.value = false
    lastAnswerFeedback.value = { isCorrect: null, correctAnswerLabel: '', message: '' }
    isSetComplete.value = false;
  }

  return {
    currentQuestion,
    nextQuestionData, // Expose if needed, though moveToNextQuestion handles it
    totalQuestionsInSet,
    currentQuestionDisplayIndex,
    setType,
    isLoading,
    lastAnswerFeedback,
    isSetComplete, // Expose completion status
    questionText,
    options,
    showFeedback,
    setInitialQuizData,
    submitAnswer,
    moveToNextQuestion, // <--- New action
    resetQuizState
  }
})