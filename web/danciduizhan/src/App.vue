<!-- 第一部分：基础结构 -->
<template>
  <div class="container">
    <!-- 顶部输入框 -->
    <div class="input-area">
      <el-input
        v-model="inputWords"
        placeholder="输入英文单词（空格分隔）"
        @change="handleInput"
        class="word-input"
      />
      <el-button type="primary" @click="startGame" :disabled="wordsList.length < 3" class="start-button">开始游戏</el-button>
    </div>

    <!-- 双人对战区域 -->
    <div class="game-area">
      <!-- 左侧玩家区域 -->
      <div class="player-area left-player">
        <PlayerPanel
          :player="players[0]"
          :current-word="currentDefinition"
          :words="playerWords[0]"
          @word-click="handleWordClick(0, $event)"
        />
      </div>

      <!-- 右侧玩家区域 -->
      <div class="player-area right-player">
        <PlayerPanel
          :player="players[1]"
          :current-word="currentDefinition"
          :words="playerWords[1]"
          @word-click="handleWordClick(1, $event)"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue';
import { ElMessage } from 'element-plus';
import PlayerPanel from './components/PlayerPanel.vue';

// 单词输入和处理
const inputWords = ref('');
const wordsList = ref([]);
// 单词中文释义映射
const wordDefinitions = {
  apple: '苹果',
  banana: '香蕉',
  orange: '橙子',
  grape: '葡萄',
  watermelon: '西瓜',
  strawberry: '草莓',
  peach: '桃子',
  pear: '梨',
  pineapple: '菠萝',
  cherry: '樱桃',
  lemon: '柠檬',
  mango: '芒果'
};

const handleInput = () => {
  wordsList.value = [...new Set(inputWords.value.split(' '))].filter(Boolean);
};

// 玩家数据
const players = reactive([
  { name: '小红', score: 0, color: '#ffe6e6' },
  { name: '小蓝', score: 0, color: '#e6f3ff' }
]);

// 游戏状态
const gameStarted = ref(false);
const currentWordIndex = ref(0);
const currentWord = ref('');
const currentDefinition = ref('');
const playerWords = reactive([[], []]);

// 开始游戏
const startGame = () => {
  if (wordsList.value.length < 3) {
    ElMessage.warning('请至少输入3个单词');
    return;
  }
  
  // 重置游戏状态
  players[0].score = 0;
  players[1].score = 0;
  gameStarted.value = true;
  currentWordIndex.value = 0;
  
  // 为每个玩家分配单词
  distributeWords();
  
  // 开始循环显示单词
  updateCurrentWord();
};

// 分配单词给玩家
const distributeWords = () => {
  // 清空现有单词
  playerWords[0] = [];
  playerWords[1] = [];
  
  // 随机分配单词给两个玩家
  wordsList.value.forEach(word => {
    const playerIndex = Math.floor(Math.random() * 2);
    playerWords[playerIndex].push(word);
  });
};

// 更新当前显示的单词
const updateCurrentWord = () => {
  if (!gameStarted.value || wordsList.value.length === 0) return;
  
  currentWord.value = wordsList.value[currentWordIndex.value];
  // 获取当前单词的中文释义，如果没有则显示"未知单词"
  currentDefinition.value = wordDefinitions[currentWord.value] || "未知单词";
  
  // 循环显示下一个单词
  currentWordIndex.value = (currentWordIndex.value + 1) % wordsList.value.length;
  
  // 每3秒更新一次单词
  setTimeout(updateCurrentWord, 3000);
};

// 处理单词点击
const handleWordClick = (playerIndex, word) => {
  if (!gameStarted.value) return;
  
  if (word === currentWord.value) {
    // 正确：加分并移除单词
    players[playerIndex].score += 10;
    playerWords[playerIndex] = playerWords[playerIndex].filter(w => w !== word);
    
    // 检查游戏是否结束
    checkGameEnd();
  }
};

// 检查游戏是否结束
const checkGameEnd = () => {
  if (playerWords[0].length === 0 && playerWords[1].length === 0) {
    gameStarted.value = false;
    
    // 判断胜负
    if (players[0].score > players[1].score) {
      ElMessage.success(`游戏结束！${players[0].name}获胜！`);
    } else if (players[0].score < players[1].score) {
      ElMessage.success(`游戏结束！${players[1].name}获胜！`);
    } else {
      ElMessage.info('游戏结束！平局！');
    }
  }
};
</script>

<style scoped>
.container {
  width: 100vw;
  height: 100vh;
  padding: 20px;
}

.input-area {
  display: flex;
  justify-content: center;
  align-items: center;
  margin-bottom: 20px;
}

.word-input {
  width: 60%;
  margin-right: 10px;
}

.start-button {
  width: 120px;
}

.game-area {
  display: flex;
  height: calc(100vh - 100px);
}

.player-area {
  flex: 1;
  padding: 20px;
  position: relative;
  border-radius: 10px;
  margin: 0 10px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}

.left-player {
  background: #ffe6e6; /* 淡粉色 */
}

.right-player {
  background: #e6f3ff; /* 淡蓝色 */
}
</style>