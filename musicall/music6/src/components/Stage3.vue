<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue';
import { songLibrary, generateSongData } from '../utils/songData.js';
import { initAudio, startMic, stopMic, getPitch, getAnalyser, getAudioContext, freqToMidi } from '../utils/audio.js';
import { scoreApi } from '../services/api';
import { loadStudentSongCatalog } from '../services/songCatalog';
import { getSession } from '../services/session';
import { getScoreRating } from '../utils/stageScore.js';

const canvasRef = ref(null);
const isRecording = ref(false); 
const isDemoPlaying = ref(false); 
const scoreDisplay = ref('得分: --');
const feedbackMsg = ref('');
const currentHzInfo = ref('-- Hz'); 
const progressRatio = ref(0);
const combo = ref(0);
const maxCombo = ref(0);
const perfectFlash = ref(false);
const particles = ref([]);
const showModal = ref(false);
const finalScoreValue = ref(0);
const finalMaxCombo = ref(0);
const rating = ref('');
const chartCanvasRef = ref(null);
const chartHistory = ref([]);
const availableSongs = ref([]);
const selectedSongOption = ref(`system:${songLibrary[0].id}`);
let particleId = 0;
let lastPerfectTime = 0;

const currentSong = ref(songLibrary[0]);
const selectedSongMeta = ref({
    source: 'system',
    teacherSongId: null
});
let songNotes = [];
let SONG_END_TIME = 120;

const backingAudio = new Audio(); 

let animationId = null;
let history = []; 
let pianoInstance = null; 

// 视觉配置
const CONFIG = {
    pxPerSec: 120,    
    cursorX: 200,     
    railWidth: 80,    
    minMidi: 60,      
    maxMidi: 72,      
    topTextHeight: 80 
};

// 左侧标尺显示的唱名
const NOTE_NAMES = {
    0: "Do", 1: "Do#", 2: "Re", 3: "Re#", 4: "Mi", 
    5: "Fa", 6: "Fa#", 7: "Sol", 8: "Sol#", 9: "La", 10: "La#", 11: "Si"
};

// 只在红线入口前做轻量去抖，避免改动现有 Canvas 主逻辑
const PITCH_STABILIZER_CONFIG = {
    minConfidence: 0.78,
    immediateDiffSemitone: 0.35,
    mediumDiffSemitone: 0.9,
    pendingToleranceSemitone: 0.35,
    mediumConfirmFrames: 2,
    largeConfirmSeconds: 0.08,
    releaseHoldSeconds: 0.1
};

function createPitchStabilizerState() {
    return {
        lastStableFreq: -1,
        lastStableMidi: null,
        lastStableTime: -1,
        pendingFreq: -1,
        pendingMidi: null,
        pendingFrames: 0,
        pendingSince: -1
    };
}

let pitchStabilizerState = createPitchStabilizerState();

function resetPitchStabilizer() {
    pitchStabilizerState = createPitchStabilizerState();
}

function acceptStablePitch(freq, midi, elapsed) {
    pitchStabilizerState.lastStableFreq = freq;
    pitchStabilizerState.lastStableMidi = midi;
    pitchStabilizerState.lastStableTime = elapsed;
    pitchStabilizerState.pendingFreq = -1;
    pitchStabilizerState.pendingMidi = null;
    pitchStabilizerState.pendingFrames = 0;
    pitchStabilizerState.pendingSince = -1;
    return freq;
}

function stabilizePitch(rawPitch, confidence, elapsed) {
    const state = pitchStabilizerState;
    const isReliablePitch = rawPitch !== -1
        && Number.isFinite(rawPitch)
        && confidence >= PITCH_STABILIZER_CONFIG.minConfidence;

    if (!isReliablePitch) {
        state.pendingFreq = -1;
        state.pendingMidi = null;
        state.pendingFrames = 0;
        state.pendingSince = -1;

        if (
            state.lastStableFreq !== -1
            && state.lastStableTime >= 0
            && elapsed - state.lastStableTime < PITCH_STABILIZER_CONFIG.releaseHoldSeconds
        ) {
            return state.lastStableFreq;
        }

        state.lastStableFreq = -1;
        state.lastStableMidi = null;
        state.lastStableTime = -1;
        return -1;
    }

    const rawMidi = freqToMidi(rawPitch);
    if (!Number.isFinite(rawMidi)) {
        return -1;
    }

    if (state.lastStableFreq === -1 || state.lastStableMidi === null) {
        return acceptStablePitch(rawPitch, rawMidi, elapsed);
    }

    const diffFromStable = Math.abs(rawMidi - state.lastStableMidi);
    if (diffFromStable <= PITCH_STABILIZER_CONFIG.immediateDiffSemitone) {
        return acceptStablePitch(rawPitch, rawMidi, elapsed);
    }

    if (
        state.pendingMidi !== null
        && Math.abs(rawMidi - state.pendingMidi) <= PITCH_STABILIZER_CONFIG.pendingToleranceSemitone
    ) {
        state.pendingFreq = rawPitch;
        state.pendingMidi = rawMidi;
        state.pendingFrames += 1;
    } else {
        state.pendingFreq = rawPitch;
        state.pendingMidi = rawMidi;
        state.pendingFrames = 1;
        state.pendingSince = elapsed;
    }

    if (diffFromStable <= PITCH_STABILIZER_CONFIG.mediumDiffSemitone) {
        if (state.pendingFrames >= PITCH_STABILIZER_CONFIG.mediumConfirmFrames) {
            return acceptStablePitch(state.pendingFreq, state.pendingMidi, elapsed);
        }
        return state.lastStableFreq;
    }

    if (
        state.pendingSince >= 0
        && elapsed - state.pendingSince >= PITCH_STABILIZER_CONFIG.largeConfirmSeconds
    ) {
        return acceptStablePitch(state.pendingFreq, state.pendingMidi, elapsed);
    }

    return state.lastStableFreq;
}

function prepareSong(song) {
    currentSong.value = song;

    const rawData = generateSongData(song);
    let accumulatedTime = song.prelude;
    songNotes = rawData.map((note, index) => {
        const item = {
            ...note,
            startTime: accumulatedTime,
            hasPlayed: false,
            index
        };
        accumulatedTime += (note.duration || 0);
        return item;
    });

    if (song.duration) {
        SONG_END_TIME = song.duration;
    } else if (songNotes.length > 0) {
        const lastNote = songNotes[songNotes.length - 1];
        SONG_END_TIME = lastNote.startTime + lastNote.duration + 1.0;
    } else {
        SONG_END_TIME = 120;
    }

    let rangeMin = 1000;
    let rangeMax = 0;
    let hasNotes = false;
    songNotes.forEach((note) => {
        if (!note.isRest && note.midi) {
            if (note.midi < rangeMin) rangeMin = note.midi;
            if (note.midi > rangeMax) rangeMax = note.midi;
            hasNotes = true;
        }
    });

    if (!hasNotes) {
        rangeMin = 60;
        rangeMax = 72;
    }

    const paddingSemitones = 4;
    CONFIG.minMidi = Math.floor(rangeMin - paddingSemitones);
    CONFIG.maxMidi = Math.ceil(rangeMax + paddingSemitones);
}

async function loadSongOptions() {
    const catalog = await loadStudentSongCatalog();
    availableSongs.value = catalog;
    const defaultSong = catalog.find(item => item.source === 'system' && item.song.id === currentSong.value.id);
    if (defaultSong) {
        selectedSongOption.value = defaultSong.optionValue;
        selectedSongMeta.value = {
            source: defaultSong.source,
            teacherSongId: defaultSong.teacherSongId
        };
    }
}

function handleSongChange(optionValue) {
    const selected = availableSongs.value.find(item => item.optionValue === optionValue);
    if (!selected) return;

    showModal.value = false;
    chartHistory.value = [];
    feedbackMsg.value = '';
    scoreDisplay.value = '得分: --';
    combo.value = 0;
    maxCombo.value = 0;
    selectedSongOption.value = optionValue;
    selectedSongMeta.value = {
        source: selected.source,
        teacherSongId: selected.teacherSongId
    };
    prepareSong(selected.song);
}

// 加载钢琴
async function loadPiano() {
    if (pianoInstance) return pianoInstance;
    const ac = getAudioContext();
    if (!window.MIDI) { window.MIDI = { Soundfont: {} }; } 
    else if (!window.MIDI.Soundfont) { window.MIDI.Soundfont = {}; }
    
    if (typeof Soundfont === 'undefined') return null;
    try {
        pianoInstance = await Soundfont.instrument(ac, 'acoustic_grand_piano', {
            format: 'mp3',
            nameToUrl: (name, sf, format) => `./soundfont/${name}-${format}.js`
        });
        return pianoInstance;
    } catch (e) {
        console.error(e);
        return null;
    }
}

function getY(midi, height) {
    const drawHeight = height - CONFIG.topTextHeight;
    const range = CONFIG.maxMidi - CONFIG.minMidi;
    return CONFIG.topTextHeight + (drawHeight - ((midi - CONFIG.minMidi) / range) * drawHeight);
}

function drawDegree(ctx, x, y, degree, octave, color) {
    if (!degree) return;
    ctx.fillStyle = color;
    ctx.textAlign = "center";
    ctx.font = "bold 20px Arial"; 
    ctx.fillText(degree, x, y);
    
    const dotRadius = 3;
    if (octave > 0) {
        ctx.beginPath(); ctx.arc(x, y - 16, dotRadius, 0, Math.PI * 2); ctx.fill();
        if (octave > 1) { ctx.beginPath(); ctx.arc(x, y - 24, dotRadius, 0, Math.PI * 2); ctx.fill(); }
    } else if (octave < 0) {
        ctx.beginPath(); ctx.arc(x, y + 8, dotRadius, 0, Math.PI * 2); ctx.fill();
        if (octave < -1) { ctx.beginPath(); ctx.arc(x, y + 16, dotRadius, 0, Math.PI * 2); ctx.fill(); }
    }
}

// --- ★★★ 核心修改：基于核心窗口命中率的评分算法 ★★★ ---
function calculateScore(limitTime = null) {
    if (history.length < 5) return 0; 
    let totalScoreSum = 0;
    let countedNotes = 0;

    songNotes.forEach(note => {
        if (note.isRest || !note.freq) return;
        
        // 如果当前时间还没走到这个音符的核心区域，就不计分，保持等待
        // 只有当时间超过音符结束时间，或者在 limitTime 模式下进行结算
        const noteEndTime = note.startTime + note.duration;
        if (limitTime !== null && note.startTime > limitTime) {
            return;
        }

        // 1. 定义核心窗口 (Core Window)
        // 掐头去尾：各去掉 20% 的时间，只评测中间 60%
        // 防止起音(Attack)和尾音(Release)的自然滑音影响分数
        const padding = note.duration * 0.2; 
        const coreStart = note.startTime + padding;
        const coreEnd = noteEndTime - padding;

        // 2. 筛选落在核心窗口内的录音点
        const coreSamples = history.filter(s => s.t >= coreStart && s.t < coreEnd && s.freq > 0);

        // 如果核心区还没采集到足够数据（比如刚开始唱），暂时不算这个音
        if (coreSamples.length < 3) {
            return; 
        }

        // 3. 计算“命中率” (Hit Rate)
        // 只要误差在 0.6 个半音以内，就算“命中”
        // 这种方式比“求平均误差”更科学，因为它允许你在核心区有轻微波动，只要大部分时间稳住就行
        const targetMidi = note.midi;
        let hitCount = 0;
        
        coreSamples.forEach(s => {
            const sungMidi = freqToMidi(s.freq);
            const diff = Math.abs(sungMidi - targetMidi);
            if (diff <= 0.6) { // 宽容度：0.6个半音
                hitCount++;
            }
        });

        const hitRate = hitCount / coreSamples.length;

        // 4. 评分逻辑
        let noteScore = 0;
        if (hitRate >= 0.6) { 
            // 如果 60% 以上的时间都准，直接满分！
            // 这就是“人声逻辑”：不要强求 100% 每一毫秒都准
            noteScore = 100; 
        } else if (hitRate >= 0.3) {
            // 30%~60% 的时间准，给个及格分
            noteScore = 60 + ((hitRate - 0.3) / 0.3) * 30; 
        } else {
            // 没稳住
            noteScore = hitRate * 100; // 线性低分
        }

        totalScoreSum += noteScore;
        countedNotes++;
    });

    if (countedNotes === 0) return 0;
    return Math.round(totalScoreSum / countedNotes);
}

function getActiveNote(time) {
    return songNotes.find(n => !n.isRest && time >= n.startTime && time < n.startTime + n.duration);
}

function resetCombo() {
    if (combo.value !== 0) combo.value = 0;
}

function triggerPerfect() {
    const now = performance.now();
    combo.value += 1;
    if (combo.value > maxCombo.value) maxCombo.value = combo.value;

    // 限制特效触发频率，防止闪瞎眼
    if (now - lastPerfectTime > 300) {
        perfectFlash.value = false;
        requestAnimationFrame(() => { perfectFlash.value = true; });
        spawnParticles();
        setTimeout(() => { perfectFlash.value = false; }, 320);
        lastPerfectTime = now;
    }
}

function spawnParticles() {
    const count = 8;
    for (let i = 0; i < count; i++) {
        const life = 400 + Math.random() * 200;
        const id = ++particleId;
        particles.value.push({
            id,
            x: 45 + Math.random() * 10,
            y: 45 + Math.random() * 12,
            life,
            delay: Math.random() * 50
        });
        setTimeout(() => {
            particles.value = particles.value.filter(p => p.id !== id);
        }, life + 90);
    }
}

const particleStyle = (p) => ({
    left: `${p.x}%`,
    top: `${p.y}%`,
    animationDuration: `${p.life}ms`,
    animationDelay: `${p.delay}ms`,
});

function handleJudgement(pitch, elapsed) {
    const activeNote = getActiveNote(elapsed);
    if (activeNote && pitch !== -1) {
        // 只有在核心窗口期才触发 Combo
        const padding = activeNote.duration * 0.2;
        if (elapsed > activeNote.startTime + padding && elapsed < activeNote.startTime + activeNote.duration - padding) {
             const diff = Math.abs(freqToMidi(pitch) - activeNote.midi);
             if (diff <= 0.6) {
                 triggerPerfect();
             } else if (diff > 1.5) {
                 resetCombo();
             }
        }
    } else if (pitch === -1 && activeNote) {
        // 核心区断了声音才断 Combo
        const padding = activeNote.duration * 0.2;
        if (elapsed > activeNote.startTime + padding && elapsed < activeNote.startTime + activeNote.duration - padding) {
             resetCombo();
        }
    }
}

function drawResultChart() {
    const c = chartCanvasRef.value;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (c.width !== c.clientWidth || c.height !== c.clientHeight) {
        c.width = c.clientWidth;
        c.height = c.clientHeight;
    }
    const w = c.width;
    const h = c.height;

    ctx.clearRect(0, 0, w, h);
    const gradient = ctx.createLinearGradient(0, 0, 0, h);
    gradient.addColorStop(0, '#0f172a');
    gradient.addColorStop(1, '#0a0d1c');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, w, h);

    ctx.strokeStyle = 'rgba(255,255,255,0.06)';
    for (let i = 0; i <= 5; i++) {
        const y = (h / 5) * i;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }

    const mapX = (t) => (t / SONG_END_TIME) * w;
    const mapY = (freq) => {
        const midi = freqToMidi(freq);
        const range = CONFIG.maxMidi - CONFIG.minMidi;
        const y = h - ((midi - CONFIG.minMidi) / range) * h;
        return Math.min(h - 5, Math.max(5, y));
    };

    // 原唱曲线
    ctx.strokeStyle = 'rgba(76, 201, 240, 0.8)';
    ctx.lineWidth = 3;
    ctx.beginPath();
    let started = false;
    songNotes.forEach(note => {
        if (note.isRest || !note.freq) return;
        const x1 = mapX(note.startTime);
        const x2 = mapX(note.startTime + note.duration);
        const y = mapY(note.freq);
        if (!started) { ctx.moveTo(x1, y); started = true; }
        else ctx.lineTo(x1, y);
        ctx.lineTo(x2, y);
    });
    ctx.stroke();

    // 实唱曲线
    const data = chartHistory.value || [];
    if (data.length > 0) {
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(255, 77, 141, 0.9)';
        ctx.lineWidth = 2.5;
        let hasStart = false;
        data.forEach(pt => {
            if (!pt || !pt.freq) return;
            const x = mapX(pt.t);
            const y = mapY(pt.freq);
            if (!hasStart) { ctx.moveTo(x, y); hasStart = true; }
            else ctx.lineTo(x, y);
        });
        ctx.stroke();
    } else {
        ctx.fillStyle = '#94a3b8';
        ctx.font = '14px Arial';
        ctx.fillText('暂无唱歌数据', 16, h / 2);
    }
}

async function saveStage3Score(finalScore) {
    const session = getSession();
    if (session?.role !== 'student') {
        return;
    }

    try {
        await scoreApi.save({
            stageCode: 'stage3',
            scoreValue: finalScore,
            rating: getScoreRating(finalScore),
            songOrigin: selectedSongMeta.value.source,
            systemSongId: selectedSongMeta.value.source === 'system' ? currentSong.value.id : null,
            teacherSongId: selectedSongMeta.value.source === 'teacher' ? selectedSongMeta.value.teacherSongId : null,
            songNameSnapshot: currentSong.value.name,
            detailJson: {
                maxCombo: maxCombo.value,
                songId: currentSong.value.id,
                songName: currentSong.value.name
            }
        });
    } catch (error) {
        console.error('Stage3 成绩保存失败', error);
    }
}

// --- 控制逻辑 ---
function stopAll() {
    isRecording.value = false;
    isDemoPlaying.value = false;
    currentHzInfo.value = '-- Hz';
    resetPitchStabilizer();
    
    const finalTime = backingAudio.currentTime;

    backingAudio.pause();
    backingAudio.currentTime = 0;
    
    stopMic();
    if (animationId) {
        cancelAnimationFrame(animationId);
        animationId = null;
    }
    progressRatio.value = 0;
    perfectFlash.value = false;
    particles.value = [];
    
    if (history.length > 0) {
        const finalScore = calculateScore(finalTime);
        finalScoreValue.value = finalScore;
        finalMaxCombo.value = maxCombo.value;
        rating.value = getScoreRating(finalScore);
        scoreDisplay.value = `最终得分: ${finalScore}`;
        chartHistory.value = history.slice();
        showModal.value = true;
        saveStage3Score(finalScore);

        if (finalScore >= 95) feedbackMsg.value = "歌神降临！太完美了！";
        else if (finalScore >= 90) feedbackMsg.value = "简直是原唱级别！";
        else if (finalScore >= 80) feedbackMsg.value = "音准很稳，继续保持！";
        else if (finalScore >= 60) feedbackMsg.value = "还可以，注意核心音准！";
        else feedbackMsg.value = "音准还需加强哦"; 
        
        nextTick(() => drawResultChart());
        history = []; 
    } else {
        feedbackMsg.value = "未检测到有效歌声";
    }
    combo.value = 0;
    maxCombo.value = 0;
}

async function startDemo() {
    if (isDemoPlaying.value) { stopAll(); return; }
    stopAll(); 
    showModal.value = false;
    combo.value = 0;
    maxCombo.value = 0;
    progressRatio.value = 0;
    
    await initAudio();
    await loadPiano();
    
    songNotes.forEach(n => n.hasPlayed = false);
    isDemoPlaying.value = true;
    scoreDisplay.value = "原唱示范中...";
    feedbackMsg.value = "";
    
    backingAudio.src = currentSong.value.demoUrl || currentSong.value.backingUrl; 
    
    playBacking();
    loop();
}

async function startPractice() {
    if (isRecording.value) { stopAll(); return; }
    stopAll(); 
    showModal.value = false;
    combo.value = 0;
    maxCombo.value = 0;
    progressRatio.value = 0;

    await initAudio();
    await loadPiano(); 
    await startMic();
    
    songNotes.forEach(n => n.hasPlayed = false);
    isRecording.value = true;
    history = [];
    resetPitchStabilizer();
    scoreDisplay.value = '评分: 0';
    feedbackMsg.value = '等待前奏...';

    backingAudio.src = currentSong.value.backingUrl;

    playBacking();
    loop();
}

async function playBacking() {
    try {
        await backingAudio.play();
        backingAudio.onended = () => stopAll();
    } catch(e) {
        console.error(e);
        alert("无法播放音频，请确保文件存在且已点击页面允许播放");
        stopAll();
    }
}

// --- 绘图循环 ---
function loop() {
    if(!isRecording.value && !isDemoPlaying.value) return;
    
    const c = canvasRef.value;
    if (!c) return;
    if (c.width !== c.clientWidth || c.height !== c.clientHeight) {
        c.width = c.clientWidth; c.height = c.clientHeight;
    }
    const ctx = c.getContext('2d');
    const w = c.width; const h = c.height;

    const ac = getAudioContext();
    const elapsed = backingAudio.currentTime;
    progressRatio.value = Math.min(1, SONG_END_TIME ? elapsed / SONG_END_TIME : 0);

    if (elapsed > SONG_END_TIME) {
        stopAll();
        return; 
    }

    if (isRecording.value) {
        const firstNoteStart = songNotes[0]?.startTime ?? 0;
        if (elapsed < firstNoteStart) {
             feedbackMsg.value = `前奏还剩 ${Math.ceil(firstNoteStart - elapsed)} 秒`;
        } else {
             feedbackMsg.value = "请演唱!";
        }
        // 实时分数不用每帧算，太耗性能，可以用简单版或者每秒算一次
        // 这里为了演示简单起见，暂不实时更新复杂分数，只更新 UI
        if (Math.random() < 0.05) { // 偶尔更新一下分数显示
             const currentScore = calculateScore(elapsed);
             scoreDisplay.value = `当前得分: ${currentScore}`;
        }
    }

    // 钢琴播放逻辑
    songNotes.forEach(note => {
        if (!note.isRest && !note.hasPlayed && note.freq && elapsed >= note.startTime) {
            let shouldPlay = false;
            if (isDemoPlaying.value) {
                shouldPlay = true; 
            } else if (isRecording.value && note.index < 7) {
                shouldPlay = true; 
            }

            if (shouldPlay && pianoInstance) {
                const midi = Math.round(freqToMidi(note.freq));
                pianoInstance.play(midi, ac.currentTime, { duration: note.duration });
            }
            note.hasPlayed = true; 
        }
    });

    let pitch = -1;
    if (isRecording.value) {
        const analyser = getAnalyser();
        if (analyser && ac) {
            const buffer = new Float32Array(analyser.fftSize);
            analyser.getFloatTimeDomainData(buffer);
            const res = getPitch(buffer, ac.sampleRate);
            pitch = stabilizePitch(res.pitch, res.confidence, elapsed);
            if (pitch !== -1) {
                history.push({ t: elapsed, freq: pitch });
                const midi = freqToMidi(pitch);
                const noteName = NOTE_NAMES[Math.round(midi) % 12];
                currentHzInfo.value = `${Math.round(pitch)}Hz (${noteName})`;
            } else {
                currentHzInfo.value = '-- Hz';
            }
            handleJudgement(pitch, elapsed);
        }
    }

    ctx.clearRect(0, 0, w, h);

    // 1. 顶部背景
    ctx.fillStyle = "#111"; 
    ctx.fillRect(0, 0, w, CONFIG.topTextHeight);
    ctx.strokeStyle = "#333";
    ctx.beginPath(); ctx.moveTo(0, CONFIG.topTextHeight); ctx.lineTo(w, CONFIG.topTextHeight); ctx.stroke();

    // 2. 左侧标尺背景
    ctx.fillStyle = "#16213e"; 
    ctx.fillRect(0, CONFIG.topTextHeight, CONFIG.railWidth, h - CONFIG.topTextHeight);
    ctx.strokeStyle = "#444"; 
    ctx.beginPath(); ctx.moveTo(CONFIG.railWidth, CONFIG.topTextHeight); ctx.lineTo(CONFIG.railWidth, h); ctx.stroke();

    // 3. 绘制左侧动态刻度
    ctx.textAlign = "right"; 
    const DEGREE_MAP = { 0: "1", 2: "2", 4: "3", 5: "4", 7: "5", 9: "6", 11: "7" };

    for (let m = Math.ceil(CONFIG.minMidi); m <= Math.floor(CONFIG.maxMidi); m++) {
        const key = m % 12; 
        if (DEGREE_MAP[key]) { 
             const y = getY(m, h);
             if (y > CONFIG.topTextHeight + 10 && y < h - 10) {
                ctx.strokeStyle = (key === 0) ? "rgba(255,255,255,0.3)" : "rgba(255,255,255,0.1)";
                ctx.beginPath(); ctx.moveTo(CONFIG.railWidth, y); ctx.lineTo(w, y); ctx.stroke();
                
                const degreeStr = DEGREE_MAP[key];
                const textX = CONFIG.railWidth - 45; 

                ctx.fillStyle = (key === 0) ? "#fff" : "#888";
                ctx.font = "bold 14px Arial"; 
                ctx.fillText(degreeStr, textX, y + 5);
             }
        }
    }

    // 绘制音轨内容
    ctx.save();
    ctx.beginPath();
    ctx.rect(CONFIG.railWidth, 0, w - CONFIG.railWidth, h); 
    ctx.clip();

    songNotes.forEach(note => {
        if (note.isRest || !note.midi) return;
        const x = CONFIG.cursorX + (note.startTime - elapsed) * CONFIG.pxPerSec;
        const width = note.duration * CONFIG.pxPerSec;

        if (x + width < CONFIG.railWidth || x > w) return;

        const y = getY(note.midi, h);
        const barH = 16; 
        const isActive = elapsed >= note.startTime && elapsed < note.startTime + note.duration;
        
        // --- ★★★ 视觉核心修改：画两层方块 ★★★ ---
        
        // 1. 底层：半透明，代表整个音符时值 (包含头尾)
        ctx.fillStyle = isActive ? "rgba(76, 201, 240, 0.3)" : "rgba(76, 201, 240, 0.15)";
        ctx.fillRect(x, y - barH/2, width, barH); // 宽一点，代表允许的范围

        // 2. 核心层：中间实心，代表评分区域 (Core Window)
        const paddingRatio = 0.2; // 20%
        const coreX = x + width * paddingRatio;
        const coreW = width * (1 - paddingRatio * 2);
        
        // 核心区颜色更亮、更实
        ctx.fillStyle = isActive ? "#4cc9f0" : "rgba(76, 201, 240, 0.6)";
        // 加点发光效果
        if (isActive) {
            ctx.shadowBlur = 10;
            ctx.shadowColor = "#4cc9f0";
        }
        ctx.fillRect(coreX, y - barH/2 + 2, coreW, barH - 4); //稍微细一点，内嵌的感觉
        ctx.shadowBlur = 0; // 还原

        // 唱名文字
        const textCenterY = CONFIG.topTextHeight / 2;
        const centerX = x + width/2;
        drawDegree(ctx, centerX, textCenterY + 25, note.degree, note.octaveOffset, isActive ? "#fff" : "#94a3b8");
        
        ctx.fillStyle = isActive ? "#ffd166" : "#cbd5e1";
        ctx.font = "16px Arial"; 
        ctx.textAlign = "center";
        ctx.fillText(note.text, centerX, textCenterY - 15);
    });

    // 播放指针
    ctx.strokeStyle = "rgba(255, 255, 255, 0.5)";
    ctx.setLineDash([5, 5]);
    ctx.beginPath(); ctx.moveTo(CONFIG.cursorX, 0); ctx.lineTo(CONFIG.cursorX, h); ctx.stroke();
    ctx.setLineDash([]);

    // 绘制用户音高轨迹
    if (isRecording.value) {
        ctx.beginPath(); ctx.strokeStyle = "#e94560"; ctx.lineWidth = 3;
        let started = false;
        for (let i = history.length - 1; i >= 0; i--) {
            const p = history[i];
            const x = CONFIG.cursorX - (elapsed - p.t) * CONFIG.pxPerSec;
            if (x < CONFIG.railWidth) break;
            
            const sungMidi = freqToMidi(p.freq);
            const y = getY(sungMidi, h);
            
            if (y > CONFIG.topTextHeight && y < h) {
                if (!started) { ctx.moveTo(x, y); started = true; }
                else { ctx.lineTo(x, y); }
            } else {
                started = false; 
            }
        }
        ctx.stroke();

        // 实时音高点 (发光球)
        if (pitch !== -1) {
            const cy = getY(freqToMidi(pitch), h);
            if (cy > CONFIG.topTextHeight && cy < h) {
                ctx.shadowBlur = 10; ctx.shadowColor = "#e94560"; ctx.fillStyle = "#fff";
                ctx.beginPath(); ctx.arc(CONFIG.cursorX, cy, 5, 0, Math.PI*2); ctx.fill();
                ctx.shadowBlur = 0;
            }
        }
    }

    ctx.restore();
    animationId = requestAnimationFrame(loop);
}

onMounted(async () => {
    prepareSong(currentSong.value);
    await loadSongOptions();
});

onUnmounted(() => {
    stopAll();
});
</script>

<template>
  <div class="stage3-box">
    <div class="top-bar">
        <div class="meta">{{ currentSong.name }} · BPM {{ currentSong.bpm }} · 1={{ currentSong.key }}</div>
        
        <div class="hz-center">🎤 {{ currentHzInfo }}</div>
    </div>

    <div class="song-select-row">
        <span class="song-select-label">练习歌曲</span>
        <el-select
          v-model="selectedSongOption"
          class="song-select"
          :teleported="false"
          :disabled="isRecording || isDemoPlaying"
          @change="handleSongChange"
        >
          <el-option
            v-for="item in availableSongs"
            :key="item.optionValue"
            :label="item.source === 'system' ? `${item.song.name}（默认）` : `${item.song.name}（教师）`"
            :value="item.optionValue"
          />
        </el-select>
    </div>

    <div class="progress-bar">
        <div class="progress-fill" :style="{ width: `${(progressRatio * 100).toFixed(1)}%` }"></div>
    </div>
    
    <div class="canvas-wrap">
        <canvas ref="canvasRef"></canvas>
        <div class="effects-layer">
            <div v-if="perfectFlash" class="perfect-text">Perfect!</div>
            <div class="combo-tag" :class="{ show: combo > 0 }">
                <span>COMBO</span>
                <strong>{{ combo }}</strong>
            </div>
            <div class="particles">
                <span 
                  v-for="p in particles" 
                  :key="p.id" 
                  class="particle" 
                  :style="particleStyle(p)"
                />
            </div>
        </div>
    </div>
    
    <div class="score-panel">
        <div class="score-main">{{ scoreDisplay }}</div>
        <div class="score-sub">{{ feedbackMsg }}</div>
    </div>
    
    <div class="controls">
        <button @click="startDemo" :disabled="isRecording" :class="{'active-btn': isDemoPlaying}">
            {{ isDemoPlaying ? '⏹ 停止播放' : '▶️ 听原唱 (示范)' }}
        </button>
        
        <button @click="startPractice" :disabled="isDemoPlaying" :class="{'stop-btn': isRecording}">
            {{ isRecording ? '⏹ 停止录音' : '🎤 我来唱 (评分)' }}
        </button>
    </div>

    <div v-if="showModal" class="modal-mask">
        <div class="modal glass-panel panel-outline">
            <div class="modal-header">
                <div>
                    <div class="modal-title">演唱结算</div>
                    <div class="modal-sub">音准核心命中率 · 评级</div>
                </div>
                <div class="rating-badge" :class="rating ? `rate-${rating.toLowerCase()}` : ''">{{ rating }}</div>
            </div>

            <div class="modal-stats">
                <div class="stat-card">
                    <div class="stat-label">总分</div>
                    <div class="stat-value">{{ finalScoreValue }}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">最高连击</div>
                    <div class="stat-value">{{ finalMaxCombo }}</div>
                </div>
            </div>

            <div class="chart-box">
                <canvas ref="chartCanvasRef"></canvas>
            </div>

            <div class="modal-actions">
                <button @click="showModal = false">关闭</button>
            </div>
        </div>
    </div>
  </div>
</template>

<style scoped>
/* 1. 调整容器高度和间距 */
.stage3-box { 
    display: flex; 
    flex-direction: column; 
    height: 80vh; /* 保持一致的高度 */
    padding: 10px 16px; 
    box-sizing: border-box; 
    gap: 6px; 
    overflow: hidden; 
}

.top-bar { 
    position: relative; 
    display: flex; 
    justify-content: space-between; 
    align-items: center; 
    margin-bottom: 4px; 
    flex-shrink: 0; 
    height: 30px;
}
.meta { color: #888; font-size: 0.8rem; }

.song-select-row {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
}

.song-select-label {
    color: #9bb0d3;
    font-size: 0.85rem;
}

.song-select {
    width: min(280px, 70vw);
}

.hz-center { 
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    background: #0f3460; 
    color: #4cc9f0; 
    padding: 2px 12px; 
    border-radius: 4px; 
    font-family: monospace; 
    font-size: 1rem; 
    font-weight: bold;
    white-space: nowrap;
}

.progress-bar {
    height: 6px;
    background: rgba(255,255,255,0.05);
    border-radius: 999px;
    border: 1px solid rgba(76, 201, 240, 0.2);
    overflow: hidden;
    box-shadow: 0 0 18px rgba(76, 201, 240, 0.2);
    flex-shrink: 0;
}
.progress-fill {
    height: 100%;
    background: linear-gradient(90deg, rgba(76, 201, 240, 0.9), rgba(255, 77, 141, 0.85));
    width: 0%;
    transition: width 0.1s linear;
}

/* 2. 确保 Canvas 区域占满剩余空间 */
.canvas-wrap { 
    flex: 1; 
    background: radial-gradient(circle at 25% 20%, rgba(76, 201, 240, 0.18), rgba(0,0,0,0.5)), #03040c; 
    border: 1px solid rgba(76, 201, 240, 0.2); 
    border-radius: 14px; 
    overflow: hidden; 
    position: relative; 
    min-height: 200px; 
    box-shadow: 0 22px 60px rgba(0, 0, 0, 0.55), 0 0 24px rgba(76, 201, 240, 0.2);
}

.effects-layer {
    position: absolute;
    inset: 0;
    pointer-events: none;
}

.perfect-text {
    position: absolute;
    left: 50%;
    top: 45%;
    transform: translate(-50%, -50%);
    color: #fff;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: 1px;
    text-shadow: 0 0 12px rgba(255, 255, 255, 0.9), 0 0 18px rgba(255, 77, 141, 0.8);
    animation: glowPulse 0.32s ease forwards;
}

.combo-tag {
    position: absolute;
    right: 16px;
    top: 14px;
    background: rgba(15, 19, 48, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 0 0 18px rgba(76, 201, 240, 0.25);
    padding: 8px 12px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    gap: 8px;
    opacity: 0;
    transform: translateY(-8px);
    transition: opacity 0.2s ease, transform 0.2s ease;
}
.combo-tag.show { opacity: 1; transform: translateY(0); }
.combo-tag span { font-size: 0.8rem; color: #8bb7ff; letter-spacing: 1px; }
.combo-tag strong { font-size: 1.6rem; color: #fff; text-shadow: 0 0 10px rgba(76, 201, 240, 0.8); animation: comboShake 0.25s ease; }

.particles { position: absolute; inset: 0; overflow: hidden; }
.particle {
    position: absolute;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: radial-gradient(circle, #fff, rgba(76, 201, 240, 0.2));
    box-shadow: 0 0 10px rgba(255, 255, 255, 0.8);
    animation-name: particleFly;
    animation-timing-function: ease-out;
    animation-fill-mode: forwards;
}

/* 3. 压缩下方分数面板的间距 */
.score-panel { text-align: center; margin: 2px 0; flex-shrink: 0; }
.score-main { font-size: 1.6rem; color: #4cc9f0; font-weight: bold; }
.score-sub { font-size: 0.9rem; color: #ffd166; height: 1.2rem; }

/* 4. 底部控制栏微调 */
.controls { 
    position: sticky; 
    bottom: 0; 
    padding: 4px 0; 

    display: flex;
    justify-content: center;
    gap: 12px;
    flex-shrink: 0;
}

.active-btn { background: #22c55e; }
.stop-btn { background: #ef4444; }

.modal-mask {
    position: fixed;
    inset: 0;
    background: rgba(4, 6, 15, 0.75);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 999;
    backdrop-filter: blur(6px);
}
.modal { width: min(720px, 90vw); padding: 18px; }
.modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.modal-title { font-size: 1.3rem; font-weight: 800; }
.modal-sub { color: #8fa7d1; font-size: 0.9rem; }
.rating-badge {
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 1.1rem;
    font-weight: 800;
    color: #fff;
    box-shadow: var(--glow-1);
    border: 1px solid rgba(255,255,255,0.12);
}
.rate-sss { background: linear-gradient(135deg, #fce043, #fb7ba2); box-shadow: 0 0 20px rgba(251, 123, 162, 0.5); }
.rate-s { background: linear-gradient(135deg, #4ade80, #22c55e); }
.rate-a { background: linear-gradient(135deg, #4cc9f0, #7c3aed); }
.rate-b { background: linear-gradient(135deg, #f59e0b, #eab308); }
.rate-c { background: linear-gradient(135deg, #f97316, #ea580c); }
.rate-d { background: linear-gradient(135deg, #ef4444, #dc2626); }

.modal-stats { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-bottom: 12px; }
.stat-card { background: rgba(255,255,255,0.03); border: 1px solid rgba(76, 201, 240, 0.2); padding: 12px; border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,0.35); }
.stat-label { color: #8fa7d1; font-size: 0.9rem; }
.stat-value { font-size: 1.6rem; font-weight: 800; color: #fff; }

.chart-box { height: 200px; border: 1px solid rgba(76, 201, 240, 0.25); border-radius: 12px; overflow: hidden; background: #050712; margin-bottom: 12px; }
.modal-actions { display: flex; justify-content: flex-end; }

@keyframes glowPulse {
    0% { opacity: 0; transform: translate(-50%, -50%) scale(0.92); }
    60% { opacity: 1; transform: translate(-50%, -50%) scale(1.08); }
    100% { opacity: 0; transform: translate(-50%, -50%) scale(1.12); }
}

@keyframes particleFly {
    0% { transform: scale(0.4) translateY(0); opacity: 1; }
    100% { transform: scale(0) translateY(-30px); opacity: 0; }
}

@keyframes comboShake {
    0% { transform: translateY(0); }
    40% { transform: translateY(-4px); }
    100% { transform: translateY(0); }
}

@media (max-width: 640px) {
    .stage3-box { height: 72vh; padding: 8px 12px; gap: 5px; }
    .top-bar { height: 26px; }
    .meta { font-size: 0.7rem; }
    .song-select-row { gap: 6px; }
    .song-select-label { font-size: 0.78rem; }
    .song-select { width: min(210px, 62vw); }
    .hz-center { font-size: 0.9rem; padding: 2px 10px;margin-left: 100px; }
    .progress-bar { height: 5px; }
    .canvas-wrap { min-height: 160px; }
    .score-main { font-size: 1.3rem; }
    .score-sub { font-size: 0.8rem; }
    .controls { gap: 10px; }
    .controls button { font-size: 0.95rem; padding: 8px 10px; }
    .modal { padding: 14px; }
    .modal-title { font-size: 1.1rem; }
    .modal-sub { font-size: 0.8rem; }
    .stat-value { font-size: 1.3rem; }
    .chart-box { height: 150px; }
    .rating-badge { font-size: 1rem; padding: 8px 12px; }

}
</style>
