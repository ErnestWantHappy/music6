<template>
    <div class="chat-container">
      <div class="messages">
        <div v-for="(msg, index) in messages" :key="index" :class="msg.role">
          <strong>{{ msg.role }}:</strong> 
          <span>{{ msg.content }}</span>
        </div>
      </div>
      <div class="input-area">
        <input
          v-model="inputMessage"
          @keyup.enter="sendMessage"
          placeholder="输入消息..."
        />
        <button @click="sendMessage">发送</button>
      </div>
    </div>
  </template>
  
  <script>
  export default {
    data() {
      return {
        inputMessage: '',
        messages: [
          { role: 'system', content: 'You are a helpful assistant.' }
        ],
        dialogHistory: [
          { role: 'system', content: 'You are a helpful assistant.' }
        ],
        isStreaming: false
      }
    },
    methods: {
      async sendMessage() {
        if (!this.inputMessage.trim() || this.isStreaming) return
        
        const userMessage = this.inputMessage
        this.inputMessage = ''
        
        // 添加用户消息
        this.messages.push({ role: 'user', content: userMessage })
        this.dialogHistory.push({ role: 'user', content: userMessage })
        
        // 添加占位回复
        this.messages.push({ role: 'assistant', content: '▌' })
        const assistantIndex = this.messages.length - 1
        
        this.isStreaming = true
        
        try {
          const response = await fetch('http://localhost:5000/chat', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              message: userMessage,
              dialog_history: this.dialogHistory
            }),
          })
  
          const reader = response.body.getReader()
          const decoder = new TextDecoder()
          let assistantContent = ''
  
          while (true) {
            const { done, value } = await reader.read()
            if (done) break
            
            const chunk = decoder.decode(value)
            const lines = chunk.split('\n\n').filter(line => line.trim())
            
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                const dataStr = line.replace('data: ', '')
                if (dataStr === '[DONE]') break
                
                try {
                  const data = JSON.parse(dataStr)
                  if (data.content) {
                    assistantContent += data.content
                    this.messages[assistantIndex].content = assistantContent + '▌'
                  }
                } catch (e) {
                  console.error('解析错误:', e)
                }
              }
            }
          }
  
          // 更新最终内容
          this.messages[assistantIndex].content = assistantContent
          this.dialogHistory.push({ role: 'assistant', content: assistantContent })
          
        } catch (error) {
          console.error('请求错误:', error)
          this.messages[assistantIndex].content = '请求出错，请重试'
        } finally {
          this.isStreaming = false
        }
      }
    }
  }
  </script>
  
  <style>
  .chat-container {
    max-width: 800px;
    margin: 0 auto;
    padding: 20px;
  }
  
  .messages div {
    margin: 10px 0;
    padding: 8px;
    border-radius: 4px;
  }
  
  .user {
    background-color: #f0f0f0;
  }
  
  .assistant {
    background-color: #e3f2fd;
  }
  
  .input-area {
    display: flex;
    gap: 10px;
    margin-top: 20px;
  }
  
  input {
    flex: 1;
    padding: 8px;
    border: 1px solid #ccc;
    border-radius: 4px;
  }
  
  button {
    padding: 8px 16px;
    background-color: #007bff;
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
  }
  
  button:hover {
    background-color: #0056b3;
  }
  </style>