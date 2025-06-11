<template>
    <div class="chat-container">
      <div class="messages" ref="messagesContainer">
        <div v-for="(msg, index) in messages" :key="index" 
             :class="['message', msg.role === 'user' ? 'user' : 'assistant']">
          <div class="bubble" v-html="msg.content"></div>
        </div>
        <div v-if="isLoading" class="thinking-bubble">
          <span class="dot-flashing"></span>
        </div>
      </div>
      
      <div class="input-area">
        <textarea v-model="inputText" 
                  @keydown.enter.prevent="sendMessage"
                  :disabled="isLoading"></textarea>
        <button @click="sendMessage" :disabled="isLoading">发送</button>
      </div>
    </div>
  </template>
  
  <script setup>
  import { ref, onMounted, nextTick } from 'vue'
  
  const messages = ref([])
  const inputText = ref('')
  const isLoading = ref(false)
  const messagesContainer = ref(null)
  
  const generateId = () => {
    return Date.now().toString(36) + Math.random().toString(36).substr(2)
  }
  
  const scrollToBottom = () => {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
  
  const sendMessage = async () => {
  if (!inputText.value.trim() || isLoading.value) return

  // 添加用户消息
  const userMessage = {
    role: 'user',
    content: inputText.value,
    id: generateId()
  }
  messages.value.push(userMessage)
  
  isLoading.value = true
  const question = inputText.value
  inputText.value = ''

  try {
    // 构建符合要求的消息序列
    const validMessages = []
    let lastRole = null

    // 过滤历史消息
    messages.value.forEach(msg => {
      if (msg.role !== lastRole) {
        validMessages.push({
          role: msg.role,
          content: msg.content
        })
        lastRole = msg.role
      }
    })

    // 确保新消息合法添加
    if (validMessages.length > 0) {
      const lastValidRole = validMessages[validMessages.length - 1].role
      if (lastValidRole === 'user') {
        validMessages.pop() // 移除最后一个用户消息（当前问题）
      }
    }

    // 添加当前问题
    validMessages.push({
      role: 'user',
      content: question
    })

    console.log('发送的消息序列:', JSON.stringify(validMessages, null, 2))

    const response = await fetch('http://localhost:8000/chat', {
      method: 'POST',
      headers: { 
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream'
      },
      body: JSON.stringify({ messages: validMessages })
    })

    // 流式处理响应...（保持原有流处理代码不变）
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let assistantMessage = { role: 'assistant', content: '', id: generateId() }
    
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      
      const chunk = decoder.decode(value)
      const eventData = chunk.match(/data: ({.*})/)?.[1]
      if (!eventData) continue
      
      const { type, content } = JSON.parse(eventData)
      
      if (type === 'thinking') {
        // 更新思考过程
        assistantMessage.content = content
        messages.value = [...messages.value.filter(m => m.id !== assistantMessage.id),
                          { role: 'assistant', content: content, id: generateId() }]
      } else {
        // 更新最终答案
        assistantMessage.content = content
        messages.value = [...messages.value.filter(m => m.id !== assistantMessage.id),
                          assistantMessage]
      }
      
      // 滚动到底部
      await nextTick()
      scrollToBottom()
    }
  } catch (error) {
    console.error('API调用失败:', error)
    messages.value.push({
      role: 'assistant',
      content: '请求出现异常，请稍后重试',
      id: generateId()
    })
  } finally {
    isLoading.value = false
  }
}
  
  onMounted(() => {
    scrollToBottom()
  })
  </script>
  
  <style scoped lang="scss">
  .chat-container {
    width: 100%;
    height: 100vh;
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem;
    
    .messages {
      flex: 1;
      overflow-y: auto;
      padding: 1rem;
      border: 1px solid #ddd;
      border-radius: 8px;
      
      .message {
        margin-bottom: 1rem;
        padding: 0.5rem;
        border-radius: 4px;
        max-width: 70%;
        
        &.user {
          background: #007bff;
          color: white;
          margin-left: auto;
        }
        
        &.assistant {
          background: #e9ecef;
          color: black;
          margin-right: auto;
        }
      }
      
      .thinking-bubble {
        display: flex;
        justify-content: flex-start;
        padding: 0.5rem;
        background: #e9ecef;
        border-radius: 4px;
        margin-right: auto;
        
        .dot-flashing {
          display: inline-block;
          width: 12px;
          height: 12px;
          background: #ddd;
          border-radius: 50%;
          margin-right: 4px;
          animation: flash 1.4s infinite;
        }
      }
    }
    
    .input-area {
      display: flex;
      gap: 1rem;
      
      textarea {
        flex: 1;
        padding: 0.5rem;
        border: 1px solid #ddd;
        border-radius: 4px;
        resize: vertical;
        min-height: 50px;
      }
      
      button {
        padding: 0.5rem 1rem;
        background: #007bff;
        color: white;
        border: none;
        border-radius: 4px;
        cursor: pointer;
        
        &:disabled {
          background: #6c757d;
          cursor: not-allowed;
        }
      }
    }
  }
  
  @keyframes flash {
    0% { transform: scale(1); }
    50% { transform: scale(1.2); }
    100% { transform: scale(1); }
  }
  </style>