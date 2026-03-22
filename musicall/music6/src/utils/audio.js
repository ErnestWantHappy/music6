// src/utils/audio.js

// 全局音频上下文单例，防止重复创建
let audioContext = null;
let analyser = null;
let microphone = null;
let micStream = null;

export async function initAudio() {
    if (!audioContext) {
        const AC = window.AudioContext || window.webkitAudioContext;
        audioContext = new AC({ latencyHint: "interactive" });
    }
    if (audioContext.state === "suspended") {
        await audioContext.resume();
    }
    return audioContext;
}

export async function startMic() {
    await initAudio();
    try {
        // 方案 A 兼容：这里不做特殊处理，只要系统插了线，
        // 浏览器会把 Line-in 识别为默认麦克风，或者弹窗让你选。
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: {
                echoCancellation: false, // 音乐模式建议关闭回声消除（除非用方案B）
                noiseSuppression: false, 
                autoGainControl: false   // 必须关闭，否则声音忽大忽小
            }
        });
        micStream = stream;
        microphone = audioContext.createMediaStreamSource(stream);
        analyser = audioContext.createAnalyser();
        analyser.fftSize = 2048;
        microphone.connect(analyser);
        return { audioContext, analyser, stream };
    } catch (e) {
        console.error("Mic Error:", e);
        throw e;
    }
}

export function stopMic() {
    if (micStream) {
        micStream.getTracks().forEach(t => t.stop());
        micStream = null;
    }
    if (microphone) {
        try { microphone.disconnect(); } catch (e) {}
        microphone = null;
    }
    // 注意：不要关闭 audioContext，因为伴奏播放还需要它
}

export function getAudioContext() {
    return audioContext;
}

export function getAnalyser() {
    return analyser;
}

// YIN 算法核心
const YIN_THRESHOLD = 0.15;
export function getPitch(buffer, sampleRate) {
    const SIZE = buffer.length;
    let rms = 0;
    for (let i = 0; i < SIZE; i++) {
        rms += buffer[i] * buffer[i];
    }
    rms = Math.sqrt(rms / SIZE);

    if (rms < 0.01) return { pitch: -1, rms, confidence: 0 };

    const yinBufferSize = Math.floor(SIZE / 2);
    const yinBuffer = new Float32Array(yinBufferSize);

    let runningSum = 0;
    yinBuffer[0] = 1;

    for (let tau = 1; tau < yinBufferSize; tau++) {
        yinBuffer[tau] = 0;
        for (let j = 0; j < yinBufferSize; j++) {
            const diff = buffer[j] - buffer[j + tau];
            yinBuffer[tau] += diff * diff;
        }
        runningSum += yinBuffer[tau];
        if (runningSum !== 0) {
            yinBuffer[tau] *= tau / runningSum;
        }
    }

    let tauEstimate = -1;
    for (let tau = 2; tau < yinBufferSize; tau++) {
        if (yinBuffer[tau] < YIN_THRESHOLD) {
            while (tau + 1 < yinBufferSize && yinBuffer[tau + 1] < yinBuffer[tau]) {
                tau++;
            }
            tauEstimate = tau;
            break;
        }
    }

    if (tauEstimate === -1) {
        let minVal = yinBuffer[1];
        tauEstimate = 1;
        for (let tau = 2; tau < yinBufferSize; tau++) {
            if (yinBuffer[tau] < minVal) {
                minVal = yinBuffer[tau];
                tauEstimate = tau;
            }
        }
        if (minVal > 0.5) return { pitch: -1, rms, confidence: 0 };
    }

    let betterTau = tauEstimate;
    if (tauEstimate > 0 && tauEstimate < yinBufferSize - 1) {
        const s0 = yinBuffer[tauEstimate - 1];
        const s1 = yinBuffer[tauEstimate];
        const s2 = yinBuffer[tauEstimate + 1];
        const denom = 2 * (2 * s1 - s2 - s0);
        if (denom !== 0) {
            betterTau = tauEstimate + (s2 - s0) / denom;
        }
    }

    const freq = sampleRate / betterTau;
    const confidence = 1 - (yinBuffer[tauEstimate] || 0);

    return { pitch: freq, rms, confidence };
}

export function freqToMidi(freq) {
    return 69 + 12 * Math.log2(freq / 440);
}

export function midiToFreq(midi) {
    return 440 * Math.pow(2, (midi - 69) / 12);
}