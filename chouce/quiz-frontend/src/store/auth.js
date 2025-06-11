// src/store/auth.js
import { defineStore } from 'pinia'
import { ref } from 'vue'
import apiClient from '../services/apiClient'
import router from '../router'
import { useQuizStore } from './quiz' // 确保引入

export const useAuthStore = defineStore('auth', () => {
  const accountNumber = ref(localStorage.getItem('accountNumber') || null)
  const studentName = ref(localStorage.getItem('studentName') || null)
  const grade = ref(localStorage.getItem('grade') ? parseInt(localStorage.getItem('grade')) : null)
  const isAuthenticated = ref(!!localStorage.getItem('accountNumber'))

  async function login(accNum, isSessionRecovery = false) { // 添加一个参数来区分调用场景
    const quizStore = useQuizStore()
    if (!isSessionRecovery) { // 只有在非会话恢复（即用户主动登录）时才重置
         quizStore.resetQuizState()
    }

    try {
      const response = await apiClient.post('/login', { accountNumber: accNum })
      const data = response.data

      if (data.error) {
        console.error("登录失败:", data.error)
        // 不论什么场景登录失败都应该登出清理
        logout() 
        return { success: false, message: data.error, data: null }
      }

      // 更新认证状态
      accountNumber.value = accNum
      studentName.value = data.studentName
      grade.value = data.grade
      isAuthenticated.value = true
      localStorage.setItem('accountNumber', accNum)
      localStorage.setItem('studentName', data.studentName)
      localStorage.setItem('grade', data.grade.toString())

      quizStore.setInitialQuizData(data) // 用后端返回的数据初始化或更新 quizStore

      // 只有在非会话恢复（即用户从登录页主动登录）时才自动跳转
      if (!isSessionRecovery) {
         router.push({ name: 'Quiz' })
      }
      
      return { success: true, data: data }

    } catch (error) {
      console.error('登录API请求错误:', error.response ? error.response.data : error.message)
      logout()
      return { success: false, message: error.response?.data?.error || '登录服务发生错误', data: null }
    }
  }

  function logout() {
    const quizStore = useQuizStore() // 获取 quizStore 实例
    quizStore.resetQuizState() // 退出登录时重置题目状态
    accountNumber.value = null
    studentName.value = null
    grade.value = null
    isAuthenticated.value = false
    localStorage.removeItem('accountNumber')
    localStorage.removeItem('studentName')
    localStorage.removeItem('grade')
    router.push({ name: 'Login' })
  }

  return { accountNumber, studentName, grade, isAuthenticated, login, logout }
})