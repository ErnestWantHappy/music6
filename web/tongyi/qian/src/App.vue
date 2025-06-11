<template>
  <div class="chat-container">
    <!-- 添加标题 -->
    <h1 class="title">AI信息科技小助手</h1>

    <!-- 聊天消息区域 -->
    <div class="messages">
      <div v-for="(msg, index) in messages" :key="index" :class="['message', msg.role]">
        <span v-if="msg.role === 'assistant'" class="assistant-icon">🤖</span>
        <!-- 修改这里：使用渲染后的HTML内容 -->
        <div class="message-content" v-html="parseMarkdown(msg.content)"></div>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="input-area">
      <input v-model="inputMessage" @keyup.enter="sendMessage" placeholder="输入消息..." />
      <button @click="sendMessage">发送</button>
    </div>
  </div>
</template>

<script>
import { marked } from 'marked';
import hljs from 'highlight.js';
import 'highlight.js/styles/github.css';
export default {
  data() {
    return {
      inputMessage: '',
      messages: [
      ],
      dialogHistory: [
      ],
      isStreaming: false
    }
  },
  methods: {
    // 新增Markdown解析方法
    parseMarkdown(content) {
      // 配置marked选项
      marked.setOptions({
        highlight: (code, lang) => {
          return hljs.highlightAuto(code).value;
        },
        breaks: true,
      });

      // 处理流式输出的光标
      const hasCursor = content.endsWith('▌');
      const cleanContent = hasCursor ? content.slice(0, -1) : content;

      // 转换Markdown并重新添加光标
      return marked.parse(cleanContent) + (hasCursor ? '▌' : '');
    },
    async sendMessage() {
    if (!this.inputMessage.trim() || this.isStreaming) return;

    const userMessage = this.inputMessage;
    this.inputMessage = '';

    // 添加用户消息
    this.messages.push({ role: 'user', content: userMessage });
    this.dialogHistory.push({ role: 'user', content: userMessage });

    // 添加占位回复
    this.messages.push({ role: 'assistant', content: '▌' });
    const assistantIndex = this.messages.length - 1;

    this.isStreaming = true;

    try {
        const response = await fetch('http://localhost:5000/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: userMessage,
                dialog_history: this.dialogHistory,
            }),
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let assistantContent = '';
        let reasoningContent = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value);
            const lines = chunk.split('\n\n').filter(line => line.trim());

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const dataStr = line.replace('data: ', '');
                    if (dataStr === '[DONE]') break;

                    try {
                        const data = JSON.parse(dataStr);
                        if (data.reasoning) {
                            reasoningContent += data.reasoning;
                            console.log("Received reasoning:", data.reasoning);
                        } else if (data.content) {
                            assistantContent += data.content;
                            this.messages[assistantIndex].content = assistantContent + '▌';
                        }
                    } catch (e) {
                        console.error('解析错误:', e);
                    }
                }
            }
        }

        // 更新最终内容
        this.messages[assistantIndex].content = assistantContent || reasoningContent;
        this.dialogHistory.push({ role: 'assistant', content: assistantContent || reasoningContent });

    } catch (error) {
        console.error('请求错误:', error);
        this.messages[assistantIndex].content = '请求出错，请重试';
    } finally {
        this.isStreaming = false;
    }
}
  }
}
</script>

<style lang="scss" scoped>
$primary-color: #007bff;
$secondary-color: #f0f0f0;
$tertiary-color: #e3f2fd;
$header-bg-color: linear-gradient(135deg, #6e8efb, #a777e3);
$text-color: #333;

.chat-container {
  max-width: 98vw;
  margin: 10px auto;
  padding: 20px;
  background-color: white;
  box-shadow: 0 4px 15px rgba(0, 0, 0, .1);
  border-radius: 15px;
  font-family: 'Arial', sans-serif;

  // 标题样式
  .title {
    text-align: center;
    color: white;
    background: $header-bg-color;
    padding: 15px;
    border-radius: 15px 15px 0 0;
    margin: -20px -20px 20px -20px;
  }

  // 消息区域样式
  .messages {
    height: 75vh;
    overflow-y: scroll;
    padding-right: 10px; // 解决滚动条遮挡内容问题

    .message {
      margin: 15px 0;
      padding: 8px 0px;
      border-radius: 10px;
      display: flex;
      align-items: center;

      span {
        word-break: break-word;
      }

      &.user {
        justify-content: flex-end;
        background-color: $secondary-color;

        span {
          margin-left: auto;
        }
      }

      &.assistant {
        background-color: $tertiary-color;

        .assistant-icon {
          margin-right: 10px;
        }
      }

      /* 原有样式基础上添加以下样式 */
      .message-content {
        white-space: pre-wrap;
        word-break: break-word;
        padding-right: 5px;
        margin-bottom: -8px;

        &:deep(pre) {
          background-color: #2d2d2d;
          color: #f8f8f2;
        }
      }

    }
  }

  // 输入区域样式
  .input-area {
    display: flex;
    gap: 10px;
    margin-top: 20px;

    input {
      flex: 1;
      padding: 12px;
      border: 1px solid #ccc;
      border-radius: 25px;
      transition: all .2s ease-in-out;

      &:focus {
        outline: none;
      }
    }

    button {
      padding: 12px 25px;
      background-color: $primary-color;
      color: white;
      border: none;
      border-radius: 25px;
      cursor: pointer;
      transition: all .2s ease-in-out;


    }
  }
}
</style>