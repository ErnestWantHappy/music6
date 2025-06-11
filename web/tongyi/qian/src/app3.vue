<template>
    <div class="chat-container">
      <div class="messages" ref="messagesContainer">
        <!-- 用户消息 -->
        <div v-for="(msg, index) in messages" 
             :key="index"
             :class="['message', msg.role]">
          <div class="bubble" 
               :data-status="msg.status"
               v-html="msg.content"></div>
        </div>
        
        <!-- 加载状态 -->
        <div v-if="isLoading" class="message assistant">
          <div class="bubble" data-status="thinking">
            <span class="thinking-text">思考中</span>
            <span class="dot-flashing"></span>
          </div>
        </div>
      </div>
  
      <!-- 输入区域 -->
      <div class="input-area">
        <div class="input-wrapper">
          <textarea v-model="inputText" 
                    @keydown.enter.prevent="sendMessage"
                    :disabled="isLoading"
                    placeholder="输入您的问题..."
                    rows="1"></textarea>
          <button @click="sendMessage" 
                  :disabled="isLoading"
                  class="send-button">
            <svg v-if="!isLoading" width="20" height="20" viewBox="0 0 24 24">
              <path fill="currentColor" d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
            </svg>
            <div v-else class="loading-dots"></div>
          </button>
        </div>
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
  if (!inputText.value.trim() || isLoading.value) return;

  // 创建用户消息对象
  const userMessage = {
    role: 'user',
    content: inputText.value.trim(),
    id: generateId(),
    timestamp: Date.now()
  };

  // 更新消息列表
  messages.value = [...messages.value, userMessage];
  inputText.value = '';
  isLoading.value = true;

  try {
    // 创建思考中消息
    const thinkingMessage = {
      role: 'assistant',
      content: '▌', // 初始光标
      id: generateId(),
      status: 'thinking',
      timestamp: Date.now()
    };
    messages.value = [...messages.value, thinkingMessage];

    // 构建API请求
    const validMessages = [];
    let lastRole = null;

    // 过滤历史消息确保交替
    messages.value.forEach(msg => {
      if (msg.role !== lastRole && msg.status !== 'thinking') {
        validMessages.push({
          role: msg.role,
          content: msg.content
        });
        lastRole = msg.role;
      }
    });

    // 发起API请求
    const response = await fetch('http://localhost:8000/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream'
      },
      body: JSON.stringify({
        messages: validMessages.filter(m => m.role === 'user' || m.role === 'assistant')
      })
    });

    // 流式数据处理
    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    let finalAnswerId = generateId();
    let isFirstChunk = true;

    // 创建最终答案消息对象
    const answerMessage = {
      role: 'assistant',
      content: '',
      id: finalAnswerId,
      status: 'answer',
      timestamp: Date.now()
    };

    let isThinkingActive = true; // 新增状态标识

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  const eventData = chunk.match(/data: ({.*})/)?.[1];
  if (!eventData) continue;
  
  const { type, content } = JSON.parse(eventData);
  
  if (type === 'thinking') {
    // 当思考状态激活时更新消息内容
    if (isThinkingActive) {
      messages.value = messages.value.map(msg => 
        msg.id === thinkingMessage.id 
          ? { ...msg, content: content + '▌' }
          : msg
      );
    }
  } else if (type === 'answer') {
    // 如果是首次接收answer类型的消息，则停止思考状态
    if (isFirstChunk) {
      isThinkingActive = false; // 关闭思考更新
      isFirstChunk = false; // 更新标志位，避免重复操作
    }

    // 增量更新最终答案（优化点）
    answerMessage.content += content;
    const existingIndex = messages.value.findIndex(m => m.id === finalAnswerId);

    if (existingIndex > -1) {
      // 更新现有答案消息
      messages.value.splice(existingIndex, 1, { ...answerMessage });
    } else {
      // 添加新答案消息
      messages.value = [...messages.value, { ...answerMessage }];
    }
  }
  
  await nextTick();
  scrollToBottom();
}
    // 流处理完成后移除光标
    answerMessage.content = answerMessage.content.trim();
    messages.value = messages.value.map(msg => 
      msg.id === finalAnswerId ? answerMessage : msg
    );

  } catch (error) {
    console.error('请求失败:', error);
    messages.value = [
      ...messages.value.filter(msg => msg.status !== 'thinking'),
      {
        role: 'assistant',
        content: '请求失败，请稍后重试',
        id: generateId(),
        status: 'error',
        timestamp: Date.now()
      }
    ];
  } finally {
    isLoading.value = false;
    // 确保移除所有思考中状态
    messages.value = messages.value.filter(msg => msg.status !== 'thinking');
    await nextTick();
    scrollToBottom();
  }
};
  
  onMounted(() => {
    scrollToBottom()
  })
  </script>
  
  <style scoped lang="scss">
  .chat-container {
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: #f9fafb;
  }
  
  .messages {
    flex: 1;
    overflow-y: auto;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  
  .message {
    max-width: 80%;
    display: flex;
    
    &.user {
      align-self: flex-end;
      justify-content: flex-end;
    }
    
    &.assistant {
      align-self: flex-start;
      justify-content: flex-start;
    }
  }
  
  .bubble {
    padding: 12px 16px;
    border-radius: 18px;
    line-height: 1.6;
    font-size: 15px;
    word-break: break-word;
    transition: all 0.2s;
    
    &[data-status="thinking"] {
      background: #f3f4f6;
      color: #4b5563;
      border: 1px solid #e5e7eb;
      
      &::after {
        content: '▌';
        animation: blink 1s infinite;
        opacity: 0.6;
      }
    }
    
    &[data-status="answer"] {
      background: white;
      color: #111827;
      box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
  }
  
  .user .bubble {
    background: #3b82f6;
    color: white;
    border-radius: 18px 18px 4px 18px;
  }
  
  .input-area {
    border-top: 1px solid #e5e7eb;
    padding: 16px;
    background: white;
  }
  
  .input-wrapper {
    display: flex;
    gap: 12px;
    max-width: 800px;
    margin: 0 auto;
    
    textarea {
      flex: 1;
      min-height: 48px;
      max-height: 200px;
      padding: 12px 16px;
      border: 1px solid #e5e7eb;
      border-radius: 12px;
      resize: none;
      font-size: 15px;
      line-height: 1.5;
      
      &:focus {
        outline: none;
        border-color: #3b82f6;
        box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.1);
      }
    }
  }
  
  .send-button {
    width: 48px;
    height: 48px;
    border: none;
    border-radius: 12px;
    background: #3b82f6;
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: all 0.2s;
    
    &:disabled {
      background: #d1d5db;
      cursor: not-allowed;
    }
    
    svg {
      margin-left: 2px;
    }
  }
  
  /* 移动端适配 */
  @media (max-width: 768px) {
    .messages {
      padding: 12px;
    }
    
    .bubble {
      font-size: 14px;
      padding: 10px 14px;
      max-width: 90%;
    }
    
    .input-area {
      padding: 12px;
    }
    
    .input-wrapper {
      gap: 8px;
      
      textarea {
        padding: 10px 14px;
        min-height: 44px;
      }
    }
    
    .send-button {
      width: 44px;
      height: 44px;
    }
  }
  
  /* 动画 */
  @keyframes blink {
    0% { opacity: 1; }
    50% { opacity: 0; }
    100% { opacity: 1; }
  }
  
  .dot-flashing {
    display: inline-flex;
    gap: 4px;
    
    &::before,
    &::after {
      content: '';
      width: 6px;
      height: 6px;
      background: #9ca3af;
      border-radius: 50%;
      animation: dot-flash 1.4s infinite;
    }
    
    &::after {
      animation-delay: 0.2s;
    }
  }
  
  @keyframes dot-flash {
    0%, 80%, 100% { opacity: 0.3; }
    40% { opacity: 1; }
  }
  </style>