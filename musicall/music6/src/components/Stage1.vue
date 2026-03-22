<script setup>
import { ref, computed, onUnmounted, watch } from 'vue';
import { notes } from '../utils/songData.js';
import { initAudio, startMic, stopMic, getPitch, getAnalyser, getAudioContext, freqToMidi } from '../utils/audio.js';
import { scoreApi } from '../services/api';
import { getSession } from '../services/session';
import { getScoreRating } from '../utils/stageScore.js';

// --- 状态管理 ---
const targetNote = ref(notes.find(n => n.name === 'La')); // 默认 La (440Hz)
const isRecording = ref(false);
const hzDisplay = ref('-- Hz');
const feedbackText = ref('准备就绪');
const feedbackColor = ref('#8bb7ff');
const ballPosition = ref(50); // 50% 是正中间
const isPerfect = ref(false);
const assessmentState = ref('idle');
const assessmentHint = ref('练习模式：实时音准反馈');
const assessmentCountdown = ref(0);

// --- 动态刻度尺数据 ---
// 我们显示从 +12 (高八度) 到 -12 (低八度) 的关键刻度
const scaleMarks = computed(() => {
  const centerFreq = targetNote.value.freq;
  // 定义要显示的刻度点（相对于中心的半音距离）
  const offsets = [
    { semi: 12, label: 'High (+8度)' },
    { semi: 7, label: '5th' },
    { semi: 0, label: targetNote.value.name }, // 中心
    { semi: -7, label: '5th' },
    { semi: -12, label: 'Low (-8度)' }
  ];

  return offsets.map(item => {
    // 频率公式: f = f0 * 2^(n/12)
    const freq = centerFreq * Math.pow(2, item.semi / 12);
    // 位置公式: top% = 50 - (semi / 12 * 50)
    // +12半音 -> 0%, 0半音 -> 50%, -12半音 -> 100%
    const top = 50 - (item.semi / 12 * 50);
    return {
      ...item,
      freq: Math.round(freq),
      top: top
    };
  });
});

// --- 音频与动画 ---
let animationId = null;
let pianoInstance = null;
const PITCH_BUFFER_SIZE = 8; 
let pitchBuffer = []; 
let assessmentInterval = null;
let assessmentTimeout = null;
let assessmentSamples = [];
let assessmentStartedAt = 0;

const ASSESS_COUNTDOWN_SECONDS = 3;
const ASSESS_DURATION_SECONDS = 6;
const ASSESS_CORE_RATIO = 0.6;
const ASSESS_WINDOW_COUNT = 6;
const ASSESS_TOLERANCE_CENTS = 40;

// --- 播放标准音 ---
async function playTone() {
  await initAudio();
  const ac = getAudioContext();
  
  if (!window.MIDI) window.MIDI = { Soundfont: {} };
  else if (!window.MIDI.Soundfont) window.MIDI.Soundfont = {};

  if (!pianoInstance) {
    if (typeof Soundfont === 'undefined') return alert("Soundfont 库未加载");
    try {
      pianoInstance = await Soundfont.instrument(ac, 'acoustic_grand_piano', {
        format: 'mp3',
        nameToUrl: (name, sf, format) => `./soundfont/${name}-${format}.js`
      });
    } catch (e) {
      console.error(e);
      return;
    }
  }

  const midi = Math.round(freqToMidi(targetNote.value.freq));
  pianoInstance.play(midi, ac.currentTime, { duration: 2 });
}

// --- 中值滤波 (去噪) ---
function getSmoothedPitch(newPitch) {
  if (newPitch === -1) {
    if (pitchBuffer.length > 0) pitchBuffer.shift(); 
    return -1;
  }
  pitchBuffer.push(newPitch);
  if (pitchBuffer.length > PITCH_BUFFER_SIZE) pitchBuffer.shift();
  const sorted = [...pitchBuffer].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
}

function clearAssessmentTimers() {
  if (assessmentInterval) {
    clearInterval(assessmentInterval);
    assessmentInterval = null;
  }
  if (assessmentTimeout) {
    clearTimeout(assessmentTimeout);
    assessmentTimeout = null;
  }
}

function collectAssessmentSample(freq) {
  if (assessmentState.value !== 'running') {
    return;
  }
  const elapsed = (performance.now() - assessmentStartedAt) / 1000;
  assessmentSamples.push({
    t: elapsed,
    freq: freq > 0 ? freq : 0
  });
}

function calculateAssessmentScore() {
  const coreStart = ASSESS_DURATION_SECONDS * ((1 - ASSESS_CORE_RATIO) / 2);
  const coreEnd = ASSESS_DURATION_SECONDS * (1 - (1 - ASSESS_CORE_RATIO) / 2);
  const coreSamples = assessmentSamples.filter((item) => item.t >= coreStart && item.t <= coreEnd);
  if (coreSamples.length === 0) {
    return {
      score: 0,
      hitCount: 0,
      totalCount: 0,
      windowResults: []
    };
  }

  const windowDuration = (coreEnd - coreStart) / ASSESS_WINDOW_COUNT;
  const windowResults = [];

  // 使用分段中值而不是逐帧命中，避免人声轻微抖动被过度扣分
  for (let index = 0; index < ASSESS_WINDOW_COUNT; index += 1) {
    const start = coreStart + index * windowDuration;
    const end = start + windowDuration;
    const windowSamples = coreSamples
      .filter((item) => item.t >= start && item.t < end && item.freq > 0)
      .map((item) => item.freq)
      .sort((a, b) => a - b);

    if (windowSamples.length === 0) {
      windowResults.push({
        index,
        medianFreq: 0,
        centsDiff: null,
        hit: false
      });
      continue;
    }

    const medianFreq = windowSamples[Math.floor(windowSamples.length / 2)];
    const centsDiff = Math.abs(1200 * Math.log2(medianFreq / targetNote.value.freq));

    windowResults.push({
      index,
      medianFreq: Math.round(medianFreq * 100) / 100,
      centsDiff: Math.round(centsDiff),
      hit: centsDiff <= ASSESS_TOLERANCE_CENTS
    });
  }

  const hitCount = windowResults.filter((item) => item.hit).length;

  return {
    score: Math.round((hitCount / windowResults.length) * 100),
    hitCount,
    totalCount: windowResults.length,
    windowResults
  };
}

async function saveAssessmentScore(result) {
  const session = getSession();
  if (session?.role !== 'student') {
    return;
  }

  try {
    await scoreApi.save({
      stageCode: 'stage1',
      scoreValue: result.score,
      rating: getScoreRating(result.score),
      songOrigin: 'system',
      systemSongId: `stage1:${targetNote.value.name}`,
      songNameSnapshot: `定海神针-${targetNote.value.name}`,
      detailJson: {
        targetNote: targetNote.value.name,
        targetFreq: targetNote.value.freq,
        hitCount: result.hitCount,
        totalCount: result.totalCount,
        windowResults: result.windowResults
      }
    });
  } catch (error) {
    console.error('Stage1 成绩保存失败', error);
  }
}

async function finishAssessment() {
  clearAssessmentTimers();
  isRecording.value = false;
  stopMic();
  cancelAnimationFrame(animationId);

  const result = calculateAssessmentScore();
  const rating = getScoreRating(result.score);
  assessmentState.value = 'idle';
  assessmentCountdown.value = 0;
  assessmentHint.value = `测评完成：${result.score} 分，评级 ${rating}`;
  feedbackText.value = result.score >= 80 ? '测评完成' : '继续加油';
  feedbackColor.value = result.score >= 80 ? '#00b894' : '#ffd166';
  hzDisplay.value = '-- Hz';
  await saveAssessmentScore(result);
}

// --- 绘图循环 ---
function drawLoop() {
  if (!isRecording.value) return;
  
  const analyser = getAnalyser();
  if(!analyser) return;

  const buffer = new Float32Array(analyser.fftSize);
  analyser.getFloatTimeDomainData(buffer);
  const ac = getAudioContext(); 
  if (!ac) return; 

  // 1. 获取音高
  const { pitch, confidence, rms } = getPitch(buffer, ac.sampleRate);
  
  let validPitch = -1;
  if (pitch !== -1 && confidence > 0.6 && rms > 0.01) {
      validPitch = pitch;
  }

  // 2. 平滑处理
  const smoothedFreq = getSmoothedPitch(validPitch);

  if (assessmentState.value === 'countdown') {
      hzDisplay.value = '-- Hz';
      animationId = requestAnimationFrame(drawLoop);
      return;
  }

  collectAssessmentSample(smoothedFreq);

  if (smoothedFreq !== -1 && pitchBuffer.length >= 3) { 
      const targetFreq = targetNote.value.freq;
      
      // 3. 计算半音差 (Semitone Difference)
      // 公式：12 * log2(唱的 / 目标的)
      const semitoneDiff = 12 * Math.log2(smoothedFreq / targetFreq);
      
      // 4. 映射到跑道位置 (可视范围 ±12 半音)
      const RANGE = 12; 
      let targetPos = 50 - (semitoneDiff / RANGE) * 50;

      // 5. 边缘吸附 (超过范围就吸在顶底)
      targetPos = Math.max(0, Math.min(100, targetPos));

      // 6. 动画插值
      ballPosition.value = ballPosition.value + (targetPos - ballPosition.value) * 0.15;

      // 7. 反馈逻辑
      hzDisplay.value = Math.round(smoothedFreq) + " Hz";
      const absDiff = Math.abs(semitoneDiff);
      
      if (absDiff < 0.25) { 
          feedbackText.value = "完美命中！";
          feedbackColor.value = "#00b894"; 
          isPerfect.value = true;
      } else if (absDiff < 1) { 
          feedbackText.value = semitoneDiff > 0 ? "偏高" : "偏低";
          feedbackColor.value = "#ffeaa7"; 
          isPerfect.value = false;
      } else { 
          // 离得远
          feedbackText.value = semitoneDiff > 0 ? "太高了" : "太低了";
          feedbackColor.value = "#ff7675"; 
          isPerfect.value = false;
      }

  } else {
      hzDisplay.value = "-- Hz";
      feedbackText.value = "请演唱...";
      feedbackColor.value = "#8bb7ff";
      isPerfect.value = false;
      // 没声音时，球慢慢回中或者变灰，这里让它保持在最后位置但变灰
  }

  animationId = requestAnimationFrame(drawLoop);
}

async function toggleRec() {
  if (assessmentState.value !== 'idle') {
    return;
  }
  if (isRecording.value) {
    isRecording.value = false;
    stopMic();
    cancelAnimationFrame(animationId);
    feedbackText.value = "练习结束";
    pitchBuffer = [];
  } else {
    try {
      await startMic();
      isRecording.value = true;
      pitchBuffer = [];
      ballPosition.value = 50; // 重置到中间
      drawLoop();
    } catch (e) {
      alert("无法启动麦克风");
      console.error(e);
    }
  }
}

async function startAssessment() {
  if (isRecording.value || assessmentState.value !== 'idle') {
    return;
  }

  try {
    await startMic();
    isRecording.value = true;
    pitchBuffer = [];
    ballPosition.value = 50;
    assessmentSamples = [];
    assessmentState.value = 'countdown';
    assessmentCountdown.value = ASSESS_COUNTDOWN_SECONDS;
    assessmentHint.value = '测评准备中：倒计时 3 秒';
    feedbackText.value = '测评倒计时 3';
    feedbackColor.value = '#4cc9f0';
    drawLoop();

    let remain = ASSESS_COUNTDOWN_SECONDS;
    assessmentInterval = setInterval(() => {
      remain -= 1;
      if (remain > 0) {
        feedbackText.value = `测评倒计时 ${remain}`;
        assessmentHint.value = `测评准备中：倒计时 ${remain} 秒`;
      } else {
        clearInterval(assessmentInterval);
        assessmentInterval = null;
        assessmentState.value = 'running';
        assessmentStartedAt = performance.now();
        assessmentCountdown.value = ASSESS_DURATION_SECONDS;
        feedbackText.value = `测评中 ${ASSESS_DURATION_SECONDS} 秒`;
        feedbackColor.value = '#00b894';
        assessmentHint.value = `测评进行中：请保持 ${ASSESS_DURATION_SECONDS} 秒稳定发声`;
        assessmentInterval = setInterval(() => {
          assessmentCountdown.value -= 1;
          if (assessmentCountdown.value > 0) {
            feedbackText.value = `测评中 ${assessmentCountdown.value} 秒`;
            assessmentHint.value = `测评进行中：还剩 ${assessmentCountdown.value} 秒，请保持稳定发声`;
          }
        }, 1000);
        assessmentTimeout = setTimeout(() => {
          finishAssessment();
        }, ASSESS_DURATION_SECONDS * 1000);
      }
    }, 1000);
  } catch (error) {
    assessmentState.value = 'idle';
    assessmentCountdown.value = 0;
    isRecording.value = false;
    assessmentHint.value = '测评启动失败';
    alert("无法启动麦克风");
    console.error(error);
  }
}

onUnmounted(() => {
  clearAssessmentTimers();
  stopMic();
  cancelAnimationFrame(animationId);
});
</script>

<template>
  <div class="stage1-container glass-panel panel-outline">
    
    <div class="top-controls">
      <el-select 
        v-model="targetNote" 
        value-key="name"
        placeholder="选择音高" 
        class="cyberpunk-select"
        :teleported="false"
        :disabled="assessmentState !== 'idle'"
      >
        <el-option v-for="n in notes" :key="n.name" :label="n.display" :value="n" />
      </el-select>
      
      <div class="hz-tag">{{ hzDisplay }}</div>
    </div>

    <div class="visual-area">
      
      <div class="scale-ruler">
        <div 
          v-for="mark in scaleMarks" 
          :key="mark.semi"
          class="scale-mark"
          :style="{ top: mark.top + '%' }"
        >
          <span class="mark-freq">{{ mark.freq }}Hz</span>
          <span class="mark-line"></span>
        </div>
      </div>

      <div class="runway-track">
        <div class="center-line"></div>
        <div class="center-glow" :class="{ active: isPerfect }"></div>
        
        <div class="ball" 
             :style="{ top: ballPosition + '%' }"
             :class="{ 
               perfect: isPerfect, 
               silent: !isRecording || hzDisplay === '-- Hz' 
             }">
        </div>
      </div>

      <div class="scale-labels">
        <div 
          v-for="mark in scaleMarks" 
          :key="mark.semi"
          class="scale-label-item"
          :style="{ top: mark.top + '%' }"
        >
          <span class="mark-line-left"></span>
          <span class="mark-text" :class="{ highlight: mark.semi === 0 }">
            {{ mark.semi > 0 ? '+' : '' }}{{ mark.semi === 0 ? 'Target' : mark.semi }}
          </span>
        </div>
      </div>
      
    </div>

    <div class="feedback-box" :style="{ color: feedbackColor }">
      {{ feedbackText }}
    </div>

    <div v-if="assessmentState !== 'idle'" class="assessment-counter">
      {{ assessmentState === 'countdown' ? `准备开始：${assessmentCountdown} 秒` : `测评剩余：${assessmentCountdown} 秒` }}
    </div>

    <div class="assessment-note">
      {{ assessmentHint }}
    </div>

    <div class="controls">
      <button @click="playTone">🔊 听标准音</button>
      <button @click="toggleRec" :class="{ 'stop-btn': isRecording }" :disabled="assessmentState !== 'idle'">
        {{ isRecording ? '⏹ 停止' : '🎤 开始练习' }}
      </button>
      <button @click="startAssessment" :disabled="isRecording">📝 开始测评</button>
    </div>
  </div>
</template>

<style scoped>
/* 1. 恢复固定高度，确保 Flex 布局生效 */
.stage1-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16px; 
  max-width: 600px;
  width: 100%;
  margin: 0 auto;
  gap: 10px;
  height: 75vh; /* 关键：固定高度 */
}

.top-controls {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  flex-shrink: 0;
}

.hz-tag {
  font-family: monospace;
  font-size: 1.2rem;
  color: #4cc9f0;
  background: rgba(0,0,0,0.4);
  padding: 6px 14px;
  border-radius: 8px;
  border: 1px solid rgba(76, 201, 240, 0.3);
  min-width: 80px;
  text-align: center;
}

/* 视觉区域：自动撑满剩余空间 */
.visual-area {
  flex: 1; 
  width: 100%;
  display: flex;
  justify-content: center;
  position: relative;
  /* 给个最小高度防止太矮 */
  min-height: 300px; 
}

/* --- 刻度尺 (左侧) --- */
.scale-ruler {
  width: 60px;
  position: relative;
  height: 100%;
  border-right: 1px solid rgba(255,255,255,0.1);
}
.scale-mark {
  position: absolute;
  right: 0;
  transform: translateY(-50%);
  display: flex;
  align-items: center;
  justify-content: flex-end;
  width: 100%;
}
.mark-freq {
  font-size: 0.75rem;
  color: #666;
  margin-right: 6px;
  font-family: monospace;
}
.mark-line {
  width: 8px;
  height: 1px;
  background: #666;
}

/* --- 跑道 (中间) --- */
.runway-track {
  width: 80px; /* 跑道加宽 */
  height: 100%;
  background: rgba(0, 0, 0, 0.3);
  border: 2px solid rgba(76, 201, 240, 0.2);
  border-radius: 40px; /* 大圆角 */
  position: relative;
  margin: 0 10px;
  box-shadow: inset 0 0 30px rgba(0,0,0,0.8);
  overflow: hidden;
}

/* --- 音名 (右侧) --- */
.scale-labels {
  width: 60px;
  position: relative;
  height: 100%;
  border-left: 1px solid rgba(255,255,255,0.1);
}
.scale-label-item {
  position: absolute;
  left: 0;
  transform: translateY(-50%);
  display: flex;
  align-items: center;
  width: 100%;
}
.mark-line-left {
  width: 8px;
  height: 1px;
  background: #666;
}
.mark-text {
  font-size: 0.75rem;
  color: #666;
  margin-left: 6px;
}
.mark-text.highlight {
  color: #4cc9f0;
  font-weight: bold;
  font-size: 0.9rem;
}

/* 准心 */
.center-line {
  position: absolute;
  top: 50%;
  width: 100%;
  height: 2px;
  background: rgba(255, 255, 255, 0.4);
  z-index: 1;
}
.center-glow {
  position: absolute;
  top: 50%;
  left: 0;
  width: 100%;
  height: 60px;
  transform: translateY(-50%);
  background: transparent;
  transition: background 0.3s;
}
.center-glow.active {
  background: linear-gradient(180deg, transparent, rgba(0, 184, 148, 0.2), transparent);
}

/* 小球 */
.ball {
  position: absolute;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 50px;
  height: 50px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 35%, #fff, #4cc9f0);
  box-shadow: 0 0 20px rgba(76, 201, 240, 0.6);
  z-index: 2;
  transition: box-shadow 0.2s, opacity 0.5s;
}
.ball.perfect {
  background: radial-gradient(circle at 35% 35%, #fff, #00b894);
  box-shadow: 0 0 25px rgba(0, 184, 148, 0.8);
}
.ball.silent {
  background: #444;
  box-shadow: none;
  opacity: 0.3; /* 无声时变暗 */
}

/* 底部 */
.feedback-box {
  font-size: 1.4rem;
  font-weight: 800;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-shadow: 0 2px 10px rgba(0,0,0,0.5);
  flex-shrink: 0;
}

.assessment-note {
  min-height: 24px;
  color: #9bb0d3;
  font-size: 0.92rem;
  flex-shrink: 0;
}

.assessment-counter {
  min-height: 24px;
  color: #4cc9f0;
  font-size: 1rem;
  font-weight: 700;
  flex-shrink: 0;
}

.controls {
  flex-shrink: 0;
  display: flex;
  gap: 14px;
  flex-wrap: wrap;
  justify-content: center;
}

/* Element Plus Override */
:deep(.cyberpunk-select) { width: 140px; }
:deep(.cyberpunk-select .el-input__wrapper) {
  background: linear-gradient(135deg, rgba(76, 201, 240, 0.15), rgba(255, 77, 141, 0.1)) !important;
  box-shadow: 0 0 0 1px rgba(76, 201, 240, 0.45) !important;
  border-radius: 12px;
}
:deep(.cyberpunk-select .el-input__inner) {
  color: #e7f1ff !important;
  font-weight: bold;
}
:deep(.cyberpunk-select .el-select__caret) { color: #4cc9f0; }
:deep(.el-popper.is-light) {
  background: rgba(19, 25, 56, 0.95) !important;
  border: 1px solid rgba(76, 201, 240, 0.3) !important;
}
:deep(.el-select-dropdown__item) { color: #9bb0d3; }
:deep(.el-select-dropdown__item.hover), 
:deep(.el-select-dropdown__item:hover) {
  background-color: rgba(76, 201, 240, 0.15) !important;
  color: #fff;
}
:deep(.el-select-dropdown__item.selected) {
  color: #ff4d8d !important;
  font-weight: bold;
}

@media (max-width: 640px) {
  .stage1-container { height: 68vh; padding: 12px; gap: 8px; }
  .visual-area { min-height: 220px; }
  .hz-tag { font-size: 1rem; padding: 4px 10px; min-width: 72px; }
  .feedback-box { font-size: 1.2rem; height: 36px; }
  .mark-freq { font-size: 0.7rem; }
  .mark-text { font-size: 0.7rem; }
  .mark-text.highlight { font-size: 0.8rem; }
  .note-name { font-size: 1rem; }
  .note-freq { font-size: 0.65rem; }
  .controls { gap: 14px; }
}
</style>
