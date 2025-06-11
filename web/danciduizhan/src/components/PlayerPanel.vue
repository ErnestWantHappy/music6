<template>
  <div class="player-panel">
    <!-- 标题栏 -->
    <div class="header">
      <h2>{{ player.name }}</h2>
      <div>得分: {{ player.score }}</div>
    </div>

    <!-- 单词释义 -->
    <div class="word-definition">
      {{ currentWord }}
    </div>

    <!-- 气泡区域 -->
    <div class="bubbles-container">
      <div
        v-for="(word, index) in words"
        :key="index"
        class="bubble"
        :class="{ wrong: wrongWord === word }"
        @click="checkWord(word)"
        :style="bubbleStyle(index)"
        ref="bubbleRefs"
      >
        {{ word }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, defineEmits, onMounted, onUnmounted } from 'vue';

const props = defineProps({
  player: Object,
  currentWord: String,
  words: Array
});

const emit = defineEmits(['word-click']);
const bubbleRefs = ref([]);

// 气泡样式生成（随机位置）
const bubbleStyle = (index) => ({
  left: `${Math.random() * 80}%`,
  top: `${Math.random() * 70 + 10}%`,
  width: `${Math.random() * 30 + 60}px`,
  height: `${Math.random() * 30 + 60}px`,
  backgroundColor: getRandomColor()
});

// 生成随机浅色
const getRandomColor = () => {
  const hue = Math.floor(Math.random() * 360);
  return `hsl(${hue}, 70%, 80%)`;
};

// 检查单词是否正确
const wrongWord = ref(null);
const checkWord = (word) => {
  if (word === props.currentWord) {
    // 正确逻辑 - 发送事件到父组件
    emit('word-click', word);
  } else {
    // 错误动画
    wrongWord.value = word;
    setTimeout(() => (wrongWord.value = null), 500);
  }
};

// 气泡动画
let animationFrameId = null;
const bubbleVelocities = [];

const initBubbleAnimation = () => {
  // 为每个气泡初始化随机速度
  bubbleVelocities.length = 0;
  for (let i = 0; i < props.words.length; i++) {
    bubbleVelocities.push({
      x: (Math.random() - 0.5) * 2, // -1 到 1 之间的随机值
      y: (Math.random() - 0.5) * 2
    });
  }
  
  // 开始动画循环
  animateBubbles();
};

const animateBubbles = () => {
  if (!bubbleRefs.value || bubbleRefs.value.length === 0) {
    animationFrameId = requestAnimationFrame(animateBubbles);
    return;
  }
  
  const container = document.querySelector('.bubbles-container');
  if (!container) {
    animationFrameId = requestAnimationFrame(animateBubbles);
    return;
  }
  
  const containerRect = container.getBoundingClientRect();
  
  bubbleRefs.value.forEach((bubble, index) => {
    if (!bubble) return;
    
    const bubbleRect = bubble.getBoundingClientRect();
    const bubbleLeft = parseFloat(bubble.style.left);
    const bubbleTop = parseFloat(bubble.style.top);
    
    // 更新位置
    let newLeft = bubbleLeft + bubbleVelocities[index].x * 0.5;
    let newTop = bubbleTop + bubbleVelocities[index].y * 0.5;
    
    // 检测边界碰撞
    if (newLeft <= 0 || newLeft >= 80) {
      bubbleVelocities[index].x *= -1;
      newLeft = bubbleLeft;
    }
    
    if (newTop <= 10 || newTop >= 80) {
      bubbleVelocities[index].y *= -1;
      newTop = bubbleTop;
    }
    
    // 应用新位置
    bubble.style.left = `${newLeft}%`;
    bubble.style.top = `${newTop}%`;
  });
  
  animationFrameId = requestAnimationFrame(animateBubbles);
};

// 组件挂载时启动动画
onMounted(() => {
  initBubbleAnimation();
});

// 组件卸载时清除动画
onUnmounted(() => {
  if (animationFrameId) {
    cancelAnimationFrame(animationFrameId);
  }
});
</script>

<style scoped>
.player-panel {
  height: 100%;
  display: flex;
  flex-direction: column;
  position: relative;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px;
  background-color: rgba(255, 255, 255, 0.3);
  border-radius: 8px;
  margin-bottom: 15px;
}

.header h2 {
  margin: 0;
  font-size: 1.5rem;
}

.word-definition {
  font-size: 2rem;
  font-weight: bold;
  text-align: center;
  padding: 20px;
  background-color: rgba(255, 255, 255, 0.5);
  border-radius: 10px;
  margin-bottom: 20px;
  min-height: 80px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.bubbles-container {
  flex: 1;
  position: relative;
  overflow: hidden;
  border-radius: 10px;
  background-color: rgba(255, 255, 255, 0.2);
}

.bubble {
  position: absolute;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: transform 0.3s, box-shadow 0.3s;
  box-shadow: 0 3px 6px rgba(0,0,0,0.1);
  font-weight: bold;
  color: #333;
  padding: 10px;
  text-align: center;
  word-break: break-word;
}

.bubble:hover {
  transform: scale(1.1);
  box-shadow: 0 5px 15px rgba(0,0,0,0.2);
}

.wrong {
  animation: shake 0.5s;
}

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-10px); }
  75% { transform: translateX(10px); }
}
</style>