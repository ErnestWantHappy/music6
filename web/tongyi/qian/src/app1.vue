<!-- App.vue -->
<template>
    <div class="chat-container">
      <div class="header">
        <h1>DeepSeek问答系统</h1>
      </div>
  
      <div ref="messagesContainer" class="messages">
        <div v-for="(msg, index) in messages" :key="index" 
             :class="['message', msg.role, { 'thinking': msg.type === 'reasoning' }]">
          <div class="avatar">
            <span v-if="msg.role === 'assistant'">🤖</span>
            <span v-else>👤</span>
          </div>
          <div class="bubble">
            <div class="thinking-header" v-if="msg.type === 'reasoning'">思考过程</div>
            <div class="content" v-html="parseMarkdown(msg.content)"></div>
          </div>
        </div>
      </div>
  
      <div class="input-area">
        <textarea v-model="inputMessage" 
                  @keydown.enter.exact.prevent="sendMessage"
                  placeholder="输入你的问题..."></textarea>
        <button @click="sendMessage" :disabled="isLoading">
          {{ isLoading ? '发送中...' : '发送' }}
        </button>
      </div>
    </div>
  </template>
  
  <script>
  import { marked } from 'marked';
  import hljs from 'highlight.js';
  import 'highlight.js/styles/atom-one-dark.css';
  
  export default {
    data() {
      return {
        inputMessage: '',
        messages: [],
        dialogHistory: [],
        isLoading: false
      }
    },
    methods: {
      parseMarkdown(content) {
        marked.setOptions({
          highlight: (code) => hljs.highlightAuto(code).value,
          breaks: true
        });
        
        const hasCursor = content.endsWith('▌');
        const cleanContent = hasCursor ? content.slice(0, -1) : content;
        return marked.parse(cleanContent) + (hasCursor ? '<span class="cursor">▌</span>' : '');
      },
      async sendMessage() {
        if (!this.inputMessage.trim() || this.isLoading) return;
  
        const userMessage = this.inputMessage;
        this.inputMessage = '';
        this.isLoading = true;
  
        // 添加用户消息
        this.messages.push({
          role: 'user',
          content: userMessage,
          type: 'question'
        });
  
        // 添加占位消息
        this.messages.push({
          role: 'assistant',
          content: '▌',
          type: 'thinking'
        });
  
        try {
          const response = await fetch('http://localhost:5000/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              message: userMessage,
              dialog_history: this.dialogHistory
            })
          });
  
          const reader = response.body.getReader();
          const decoder = new TextDecoder();
          let answerBuffer = '';
          let reasoningBuffer = '';
  
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
  
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n\n').filter(l => l.trim());
  
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                const dataStr = line.replace('data: ', '');
                if (dataStr === '[DONE]') break;
  
                const data = JSON.parse(dataStr);
                switch (data.type) {
                  case 'reasoning':
                    reasoningBuffer = data.content;
                    this.updateLastMessage(reasoningBuffer, 'reasoning');
                    break;
                  
                  case 'divider':
                    this.addDivider();
                    break;
  
                  case 'answer':
                    answerBuffer += data.content;
                    this.updateLastMessage(answerBuffer, 'answer');
                    break;
                }
              }
            }
          }
  
          // 保存对话历史
          this.dialogHistory.push({ role: 'user', content: userMessage });
          this.dialogHistory.push({ role: 'assistant', content: answerBuffer });
  
        } catch (error) {
          console.error('请求错误:', error);
          this.updateLastMessage('请求出错，请重试', 'error');
        } finally {
          this.isLoading = false;
          this.$nextTick(() => {
            this.$refs.messagesContainer.scrollTop = this.$refs.messagesContainer.scrollHeight;
          });
        }
      },
      updateLastMessage(content, type) {
        const lastIndex = this.messages.length - 1;
        this.messages[lastIndex] = {
          role: 'assistant',
          content: content + (type === 'answer' ? '▌' : ''),
          type: type === 'answer' ? 'answer' : 'reasoning'
        };
      },
      addDivider() {
        this.messages.push({
          role: 'system',
          content: '以下是我的回答：',
          type: 'divider'
        });
      }
    }
  }
  </script>
  
  <style lang="scss">
  $primary: #2d6df6;
  $background: #f5f7fb;
  $border: #e0e4ec;
  
  .chat-container {
    display: flex;
    flex-direction: column;
    height: 100vh;
    max-width: 800px;
    margin: 0 auto;
    background: white;
  
    .header {
      padding: 1rem;
      background: $background;
      border-bottom: 1px solid $border;
      
      h1 {
        margin: 0;
        font-size: 1.25rem;
        color: #1a1a1a;
        text-align: center;
      }
    }
  
    .messages {
      flex: 1;
      overflow-y: auto;
      padding: 1rem;
      background: $background;
  
      .message {
        display: flex;
        gap: 12px;
        margin-bottom: 1.5rem;
  
        .avatar {
          flex-shrink: 0;
          width: 32px;
          height: 32px;
          background: white;
          border-radius: 6px;
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
  
        .bubble {
          max-width: 80%;
          padding: 12px 16px;
          border-radius: 12px;
          background: white;
          box-shadow: 0 2px 4px rgba(0,0,0,0.05);
          line-height: 1.6;
  
          .thinking-header {
            font-size: 0.875rem;
            color: #666;
            margin-bottom: 8px;
            font-weight: 500;
          }
  
          .content {
            pre {
              background: #f8f8f8;
              padding: 12px;
              border-radius: 8px;
              overflow-x: auto;
            }
  
            code {
              font-family: 'JetBrains Mono', monospace;
              font-size: 0.9em;
            }
  
            .cursor {
              animation: blink 1s infinite;
            }
          }
        }
  
        &.assistant.thinking {
          .bubble {
            background: #f8f9fe;
            border: 1px solid $border;
          }
        }
  
        &.user {
          flex-direction: row-reverse;
          
          .bubble {
            background: $primary;
            color: white;
          }
        }
  
        &.system {
          justify-content: center;
          color: #666;
          font-size: 0.875rem;
          margin: 1rem 0;
        }
      }
    }
  
    .input-area {
      padding: 1rem;
      background: white;
      border-top: 1px solid $border;
      display: flex;
      gap: 12px;
  
      textarea {
        flex: 1;
        padding: 12px;
        border: 1px solid $border;
        border-radius: 12px;
        resize: none;
        min-height: 48px;
        font-family: inherit;
      }
  
      button {
        padding: 0 24px;
        background: $primary;
        color: white;
        border: none;
        border-radius: 12px;
        cursor: pointer;
        transition: opacity 0.2s;
  
        &:disabled {
          opacity: 0.7;
          cursor: not-allowed;
        }
      }
    }
  }
  
  @media (max-width: 640px) {
    .chat-container {
      .messages {
        .message {
          .bubble {
            max-width: 90%;
            font-size: 0.9rem;
          }
        }
      }
      
      .input-area {
        flex-direction: column;
        
        button {
          width: 100%;
          padding: 12px;
        }
      }
    }
  }
  
  @keyframes blink {
    50% { opacity: 0; }
  }
  </style>