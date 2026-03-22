// src/utils/songData.js

export const MusicTheory = {
    intervals: { 1:0, 2:2, 3:4, 4:5, 5:7, 6:9, 7:11 },
    keyFrequencies: {
        "C": 261.63, "D": 293.66, "E": 329.63,
        "F": 349.23, "G": 392.00, "A": 440.00, "B": 493.88
    },
    getFrequency(degree, octaveOffset = 0, key = "C") {
        if (!degree || degree === 0) return 0;
        const baseFreq = this.keyFrequencies[key] || 261.63;
        const semiTones = this.intervals[degree];
        if (semiTones === undefined) return 0;
        const totalSemiTones = semiTones + (octaveOffset * 12);
        return baseFreq * Math.pow(2, totalSemiTones / 12);
    },
    getDuration(beats, bpm) {
        return beats * (60 / bpm);
    }
};

// 基础音阶供练习使用 (Stage1/Stage2 可能用到，保留)
export const baseNotes = [
    { name: "Do",  freq: 261.63, display: "Do (C4)" },
    { name: "Re",  freq: 293.66, display: "Re (D4)" },
    { name: "Mi",  freq: 329.63, display: "Mi (E4)" },
    { name: "Fa",  freq: 349.23, display: "Fa (F4)" },
    { name: "Sol", freq: 392.00, display: "Sol (G4)" },
    { name: "La",  freq: 440.00, display: "La (A4)" },
    { name: "Si",  freq: 493.88, display: "Si (B4)" }
];

// 计算音分范围
function calculateRange(freq) {
    const low = freq * Math.pow(2, -50/1200);
    const high = freq * Math.pow(2, 50/1200);
    return { low: low.toFixed(1), high: high.toFixed(1) };
}

export const notes = baseNotes.map(n => {
    const range = calculateRange(n.freq);
    return { ...n, low: range.low, high: range.high };
});

// === 核心架构变更：歌单库 ===
export const songLibrary = [
    {
        id: "twinkle_star",
        name: "小星星",
        bpm: 110,
        key: "C",
        prelude: 4.08, // 前奏时长（秒）根据这首歌的实际前奏长度人工手动调整
        // ★★★ 新增：手动指定总时长（秒） ★★★
        // 如果不填这个字段，系统会自动计算：最后一个音符时间 + 4秒
        // 如果填了（例如 30），系统就会严格在 30秒 时结束
        // duration: 30, 
        backingUrl: "./backing.mp3",
        demoUrl: "./yuan.mp3",
        score: [
            // ... (原有的乐谱数据) ...
             { t:"一", d:1, o:0, b:1 }, { t:"闪", d:1, o:0, b:1 }, { t:"一", d:5, o:0, b:1 }, { t:"闪", d:5, o:0, b:1 },
            { t:"亮", d:6, o:0, b:1 }, { t:"晶", d:6, o:0, b:1 }, { t:"晶", d:5, o:0, b:2 },
            // 第二句
            { t:"满", d:4, o:0, b:1 }, { t:"天", d:4, o:0, b:1 }, { t:"都", d:3, o:0, b:1 }, { t:"是", d:3, o:0, b:1 },
            { t:"小", d:2, o:0, b:1 }, { t:"星", d:2, o:0, b:1 }, { t:"星", d:1, o:0, b:2 },
            // 第三句
            { t:"挂", d:5, o:0, b:1 }, { t:"在", d:5, o:0, b:1 }, { t:"天", d:4, o:0, b:1 }, { t:"空", d:4, o:0, b:1 },
            { t:"放", d:3, o:0, b:1 }, { t:"光", d:3, o:0, b:1 }, { t:"明", d:2, o:0, b:2 },
            // 第四句
            { t:"好", d:5, o:0, b:1 }, { t:"像", d:5, o:0, b:1 }, { t:"许", d:4, o:0, b:1 }, { t:"多", d:4, o:0, b:1 },
            { t:"小", d:3, o:0, b:1 }, { t:"眼", d:3, o:0, b:1 }, { t:"睛", d:2, o:0, b:2 },
             { t:"太", d:1, o:0, b:1 }, { t:"阳", d:1, o:0, b:1 }, { t:"慢", d:5, o:0, b:1 }, { t:"慢", d:5, o:0, b:1 },
            { t:"向", d:6, o:0, b:1 }, { t:"西", d:6, o:0, b:1 }, { t:"沉", d:5, o:0, b:2 },
            // 第二句
            { t:"乌", d:4, o:0, b:1 }, { t:"鸦", d:4, o:0, b:1 }, { t:"回", d:3, o:0, b:1 }, { t:"家", d:3, o:0, b:1 },
            { t:"一", d:2, o:0, b:1 }, { t:"群", d:2, o:0, b:1 }, { t:"群", d:1, o:0, b:2 },
            // 第三句
            { t:"星", d:5, o:0, b:1 }, { t:"星", d:5, o:0, b:1 }, { t:"眨", d:4, o:0, b:1 }, { t:"着", d:4, o:0, b:1 },
            { t:"小", d:3, o:0, b:1 }, { t:"眼", d:3, o:0, b:1 }, { t:"睛", d:2, o:0, b:2 },
            // 第四句
            { t:"闪", d:5, o:0, b:1 }, { t:"闪", d:5, o:0, b:1 }, { t:"烁", d:4, o:0, b:1 }, { t:"烁", d:4, o:0, b:1 },
            { t:"到", d:3, o:0, b:1 }, { t:"天", d:3, o:0, b:1 }, { t:"明", d:2, o:0, b:2 },
            // 第五句
            { t:"一", d:1, o:0, b:1 }, { t:"闪", d:1, o:0, b:1 }, { t:"一", d:5, o:0, b:1 }, { t:"闪", d:5, o:0, b:1 },
            { t:"亮", d:6, o:0, b:1 }, { t:"晶", d:6, o:0, b:1 }, { t:"晶", d:5, o:0, b:2 },
            // 第六句
            { t:"满", d:4, o:0, b:1 }, { t:"天", d:4, o:0, b:1 }, { t:"都", d:3, o:0, b:1 }, { t:"是", d:3, o:0, b:1 },
            { t:"小", d:2, o:0, b:1 }, { t:"星", d:2, o:0, b:1 }, { t:"星", d:1, o:0, b:2 }
        ]
    }
];

// 修改：接收 songConfig 对象作为参数
export function generateSongData(songConfig) {
    if (!songConfig) return [];
    return songConfig.score.map(note => {
        const isRest = note.rest || note.d === 0 || note.t === "0";
        const freq = isRest ? null : MusicTheory.getFrequency(note.d, note.o, songConfig.key);
        const duration = MusicTheory.getDuration(note.b, songConfig.bpm);
        const midi = freq > 0 ? (69 + 12 * Math.log2(freq/440)) : null;
        
        let display = "0";
        if (!isRest) {
            const up = note.o > 0 ? "·".repeat(note.o) : "";
            const down = note.o < 0 ? ",".repeat(Math.abs(note.o)) : "";
            display = `${note.d}${up}${down}`;
        }

        return {
            text: isRest ? "—" : note.t,
            degree: isRest ? null : note.d,
            octaveOffset: isRest ? 0 : note.o,
            freq,
            duration,
            midi,
            display,
            beats: note.b,
            isRest
        };
    });
}