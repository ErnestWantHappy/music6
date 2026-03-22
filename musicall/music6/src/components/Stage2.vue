<script setup>
import { ref, onMounted, onUnmounted } from 'vue';
import { notes } from '../utils/songData.js';
import { initAudio, startMic, stopMic, getPitch, getAnalyser, getAudioContext, freqToMidi } from '../utils/audio.js';
import { scoreApi } from '../services/api';
import { getSession } from '../services/session';
import { getScoreRating } from '../utils/stageScore.js';

const canvasRef = ref(null);
const isRecording = ref(false);
const currentInfo = ref('当前音高: --');
const assessmentState = ref('idle');
const assessmentHint = ref('自由练习：点击音符播放 · 实时检测');
let animationId = null;
let history = []; // 存储绘图历史
let pianoInstance = null; 
let assessmentTimer = null;
let assessmentNoteIndex = 0;
let assessmentNoteSamples = [];
let assessmentResults = [];

const ASSESS_DURATION_PER_NOTE = 2000;

// 播放钢琴音
async function playNote(note) {
    await initAudio();
    const ac = getAudioContext();

    if (!window.MIDI) { window.MIDI = { Soundfont: {} }; } 
    else if (!window.MIDI.Soundfont) { window.MIDI.Soundfont = {}; }

    if (!pianoInstance) {
        if (typeof Soundfont === 'undefined') return alert("Soundfont未加载");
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

    const midi = Math.round(freqToMidi(note.freq));
    pianoInstance.play(midi, ac.currentTime, { duration: 1.5 });
}

function clearAssessmentTimer() {
    if (assessmentTimer) {
        clearInterval(assessmentTimer);
        assessmentTimer = null;
    }
}

function finalizeAssessmentNote() {
    const target = notes[assessmentNoteIndex];
    const validSamples = assessmentNoteSamples.filter(item => item > 0).sort((a, b) => a - b);
    let medianFreq = 0;
    if (validSamples.length > 0) {
        medianFreq = validSamples[Math.floor(validSamples.length / 2)];
    }
    const centsDiff = medianFreq > 0 ? Math.abs(1200 * Math.log2(medianFreq / target.freq)) : Infinity;
    const hit = centsDiff <= 50;
    assessmentResults.push({
        note: target.name,
        targetFreq: target.freq,
        medianFreq: medianFreq ? Math.round(medianFreq * 100) / 100 : 0,
        centsDiff: Number.isFinite(centsDiff) ? Math.round(centsDiff) : null,
        hit
    });
}

async function saveAssessmentScore(score) {
    const session = getSession();
    if (session?.role !== 'student') {
        return;
    }

    try {
        await scoreApi.save({
            stageCode: 'stage2',
            scoreValue: score,
            rating: getScoreRating(score),
            songOrigin: 'system',
            systemSongId: 'stage2:do-re-mi-fa-sol-la-si',
            songNameSnapshot: '音阶爬坡测评',
            detailJson: {
                results: assessmentResults
            }
        });
    } catch (error) {
        console.error('Stage2 成绩保存失败', error);
    }
}

async function finishAssessment() {
    clearAssessmentTimer();
    isRecording.value = false;
    stopMic();
    cancelAnimationFrame(animationId);

    const hitCount = assessmentResults.filter(item => item.hit).length;
    const score = Math.round((hitCount / notes.length) * 100);
    assessmentState.value = 'idle';
    assessmentHint.value = `测评完成：${score} 分，评级 ${getScoreRating(score)}`;
    currentInfo.value = `测评完成：命中 ${hitCount}/${notes.length}`;
    await saveAssessmentScore(score);
}

function draw() {
    if (!isRecording.value || !canvasRef.value) return;
    
    const c = canvasRef.value;
    if (c.width !== c.clientWidth || c.height !== c.clientHeight) {
        c.width = c.clientWidth;
        c.height = c.clientHeight;
    }

    const ctx = c.getContext('2d');
    const w = c.width;
    const h = c.height;
    
    const analyser = getAnalyser();
    if (!analyser) {
        animationId = requestAnimationFrame(draw);
        return;
    }

    const buffer = new Float32Array(analyser.fftSize);
    analyser.getFloatTimeDomainData(buffer);
    const ac = getAudioContext();
    if (!ac) return; 

    const { pitch } = getPitch(buffer, ac.sampleRate);
    
    // 存入历史
    history.push(pitch === -1 ? null : pitch);
    // 限制历史长度：只要足够画满半个屏幕就行 (假设每个点间隔3px)
    // 稍微存多一点避免边缘断裂
    if (history.length > w) history.shift();

    // --- 绘图逻辑 (核心修改) ---
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, w, h);
    
    // 1. 画背景参考线
    notes.forEach(n => {
        const base = Math.log2(240);
        const range = Math.log2(550) - base;
        const y = h - ((Math.log2(n.freq) - base) / range) * h;
        
        ctx.strokeStyle = "#333";
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
        ctx.fillStyle = "#666"; 
        ctx.font = "12px Arial";
        ctx.fillText(n.name, 5, y - 4);
    });

    // 2. 画中央准星 (十字准心)
    const centerX = w / 2; // 屏幕正中间
    
    ctx.strokeStyle = "rgba(255, 255, 255, 0.2)";
    ctx.setLineDash([5, 5]); // 虚线
    ctx.beginPath(); 
    ctx.moveTo(centerX, 0); 
    ctx.lineTo(centerX, h); 
    ctx.stroke();
    ctx.setLineDash([]); // 还原实线

    // 3. 画音高曲线 (从中间向左画)
    // 逻辑：history最后一个元素在 centerX，倒数第二个在 centerX - 3px ...
    ctx.beginPath();
    ctx.strokeStyle = "#e94560";
    ctx.lineWidth = 3;
    
    // 间距 (速度)：每个点之间隔多少像素
    const speed = 4; 

    // 从最新的数据开始倒着遍历
    let hasStarted = false;
    for (let i = 0; i < history.length; i++) {
        // history[history.length - 1] 是最新的
        const dataIndex = history.length - 1 - i;
        const f = history[dataIndex];
        
        // 计算 x 坐标：中心点往左推
        const x = centerX - (i * speed);
        
        // 如果画出屏幕左边了，就停止，节省性能
        if (x < 0) break;

        if (f) {
            const base = Math.log2(240);
            const range = Math.log2(550) - base;
            const y = h - ((Math.log2(f) - base) / range) * h;
            
            if (!hasStarted) {
                ctx.moveTo(x, y);
                hasStarted = true;
            } else {
                ctx.lineTo(x, y);
            }
        } else {
            // 如果遇到断音 (null)，结束当前线条，下次重新 moveTo
            hasStarted = false; 
        }
    }
    ctx.stroke();

    // 4. 画当前的音高点 (发光的小球)
    if (assessmentState.value === 'running' && assessmentNoteIndex < notes.length) {
        assessmentNoteSamples.push(pitch === -1 ? 0 : pitch);
    }

    if (pitch !== -1) {
        const base = Math.log2(240);
        const range = Math.log2(550) - base;
        const currentY = h - ((Math.log2(pitch) - base) / range) * h;

        // 外发光
        ctx.shadowBlur = 15;
        ctx.shadowColor = "#e94560";
        ctx.fillStyle = "#fff";
        
        ctx.beginPath();
        ctx.arc(centerX, currentY, 6, 0, Math.PI * 2);
        ctx.fill();
        
        // 还原阴影，免得影响其他绘制
        ctx.shadowBlur = 0;
        
        currentInfo.value = assessmentState.value === 'running'
          ? `当前: ${Math.round(pitch)} Hz · 目标: ${notes[assessmentNoteIndex]?.name || '--'}`
          : `当前: ${Math.round(pitch)} Hz`;
    } else {
        currentInfo.value = assessmentState.value === 'running'
          ? `当前音高: -- · 目标: ${notes[assessmentNoteIndex]?.name || '--'}`
          : '当前音高: --';
    }
    
    animationId = requestAnimationFrame(draw);
}

async function toggleRec() {
    if (assessmentState.value !== 'idle') {
        return;
    }
    if (isRecording.value) {
        isRecording.value = false;
        stopMic();
        cancelAnimationFrame(animationId);
    } else {
        try {
            await startMic();
            isRecording.value = true;
            // 不清空 history，这样如果你暂停再开始，之前的还在左边，体验更好
            // history = []; 
            draw();
        } catch (e) {
            alert("麦克风启动失败");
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
        history = [];
        assessmentResults = [];
        assessmentNoteSamples = [];
        assessmentNoteIndex = 0;
        assessmentState.value = 'running';
        assessmentHint.value = `测评进行中：请跟唱 ${notes[0].name}`;
        playNote(notes[0]);
        draw();

        assessmentTimer = setInterval(() => {
            finalizeAssessmentNote();
            assessmentNoteIndex += 1;

            if (assessmentNoteIndex >= notes.length) {
                finishAssessment();
                return;
            }

            assessmentNoteSamples = [];
            assessmentHint.value = `测评进行中：请跟唱 ${notes[assessmentNoteIndex].name}`;
            playNote(notes[assessmentNoteIndex]);
        }, ASSESS_DURATION_PER_NOTE);
    } catch (error) {
        assessmentState.value = 'idle';
        isRecording.value = false;
        assessmentHint.value = '测评启动失败';
        alert("麦克风启动失败");
        console.error(error);
    }
}

onUnmounted(() => {
    clearAssessmentTimer();
    stopMic();
    cancelAnimationFrame(animationId);
});
</script>

<template>
  <div class="stage2-wrapper glass-panel panel-outline">
    <div class="status-badge">点击音符播放 · 实时检测</div>
    
    <div class="grid">
       <button v-for="n in notes" :key="n.name" class="note-btn" :disabled="assessmentState !== 'idle'" @click="playNote(n)">
         <span class="note-name">{{ n.name }}</span>
         <span class="note-freq">{{ n.freq }}Hz</span>
       </button>
    </div>

    <div class="canvas-box">
      <canvas ref="canvasRef"></canvas>
    </div>

    <div class="info">{{ currentInfo }}</div>

    <div class="assessment-note">{{ assessmentHint }}</div>
    
    <div class="controls">
        <button @click="toggleRec" :class="{'stop-btn': isRecording}" :disabled="assessmentState !== 'idle'">
            {{ isRecording ? '⏹ 停止检测' : '🎤 开启实时检测' }}
        </button>
        <button @click="startAssessment" :disabled="isRecording">📝 开始测评</button>
    </div>
  </div>
</template>

<style scoped>
.stage2-wrapper { 
    display: flex; 
    flex-direction: column; 
    height: 80vh; 
    padding: 16px; 
    box-sizing: border-box;
    overflow: auto;
    gap: 10px;
}

.status-badge {
    text-align: center;
    color: #b3c8ff;
    font-size: 0.9rem;
    flex-shrink: 0;
    padding: 6px 10px;
    border-radius: 12px;
    border: 1px solid rgba(76, 201, 240, 0.25);
    background: rgba(255,255,255,0.04);
    box-shadow: 0 0 16px rgba(76, 201, 240, 0.15);
}

.grid { 
    display: grid; 
    grid-template-columns: repeat(4, 1fr); 
    gap: 8px; 
    flex-shrink: 0; 
}

.note-btn { 
    margin: 0; 
    padding: 12px 5px; 
    background: linear-gradient(135deg, rgba(76, 201, 240, 0.15), rgba(255, 77, 141, 0.12));
    border-radius: 10px;
    display: flex;
    flex-direction: column;
    align-items: center;
    line-height: 1.2;
    border: 1px solid rgba(76, 201, 240, 0.25);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35), 0 0 14px rgba(76, 201, 240, 0.2);
}
.note-name { font-size: 1.1rem; font-weight: bold; }
.note-freq { font-size: 0.7rem; opacity: 0.8; }

.canvas-box { 
    flex: 1; 
    background: radial-gradient(circle at 30% 20%, rgba(76, 201, 240, 0.15), rgba(0,0,0,0.35)),
                #05050d; 
    border: 1px solid rgba(76, 201, 240, 0.2); 
    border-radius: 12px;
    overflow: hidden;
    position: relative;
    min-height: 0; 
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.45), 0 0 24px rgba(76, 201, 240, 0.18);
}

.info { 
    text-align: center; 
    margin: 10px 0; 
    font-size: 1.1rem; 
    flex-shrink: 0;
}

.assessment-note {
    text-align: center;
    color: #9bb0d3;
    min-height: 20px;
    font-size: 0.9rem;
    flex-shrink: 0;
}

.controls {
    position: sticky;
    bottom: 0;
    text-align: center;
    flex-shrink: 0;
    padding: 10px 0 4px;
    display: flex;
    justify-content: center;
    gap: 20px;
    background: linear-gradient(180deg, transparent 0%, rgba(0,0,0,0.35) 60%, rgba(0,0,0,0.6) 100%);
}

@media (max-height: 600px) {
    .note-btn { padding: 8px 2px; }
    .note-name { font-size: 0.9rem; }
    .status-badge { display: none; }
}

@media (max-width: 640px) {
    .stage2-wrapper { height: 70vh; padding: 12px; gap: 8px; }
    .status-badge { font-size: 0.8rem; padding: 5px 8px; }
    .note-btn { padding: 10px 4px; }
    .note-name { font-size: 1rem; }
    .note-freq { font-size: 0.65rem; }
    .info { font-size: 1rem; margin: 8px 0; }
    .controls { gap: 14px; padding: 8px 0 4px; }
}
</style>
