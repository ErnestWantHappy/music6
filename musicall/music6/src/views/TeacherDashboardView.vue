<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { teacherApi } from '../services/api';
import { clearSession, getSession } from '../services/session';

const router = useRouter();
const session = getSession();

const activeTab = ref('reports');
const gradeNo = ref(1);
const classNo = ref(1);
const stageCode = ref('stage1');
const overview = ref([]);
const students = ref([]);
const songs = ref([]);
const loadingOverview = ref(false);
const loadingStudents = ref(false);
const loadingSongs = ref(false);
const previewPanels = ref([]);
const scoreDialogVisible = ref(false);
const songMode = ref('create');
const editingSong = ref(null);

const degreeOptions = [
  { label: '休止(0)', value: 0 },
  { label: '1', value: 1 },
  { label: '2', value: 2 },
  { label: '3', value: 3 },
  { label: '4', value: 4 },
  { label: '5', value: 5 },
  { label: '6', value: 6 },
  { label: '7', value: 7 }
];

const beatOptions = ['0.5', '1', '1.5', '2', '3', '4'];

const songForm = reactive({
  name: '',
  bpm: 110,
  key: 'C',
  prelude: 4.08,
  duration: ''
});

const backingFile = ref(null);
const demoFile = ref(null);
const noteRows = ref([]);
const fileInputVersion = ref(0);
let noteRowSeed = 0;

const stageOptions = [
  { label: '定海神针', value: 'stage1' },
  { label: '音阶爬坡', value: 'stage2' },
  { label: 'K歌实战', value: 'stage3' }
];

const chartMax = computed(() => {
  const values = overview.value.map((item) => item.avgLatestScore || 0);
  return Math.max(100, ...values);
});

const isEditing = computed(() => songMode.value === 'edit');

const formTitle = computed(() => (isEditing.value ? '编辑歌曲' : '新增歌曲'));

const formTip = computed(() => {
  if (isEditing.value && editingSong.value) {
    return `正在编辑歌曲：${editingSong.value.songCode}，修改后点击“保存修改”。`;
  }
  return '歌曲编号由系统自动生成，老师只需要录入歌曲基本信息和逐音乐谱。';
});

const submitButtonText = computed(() => (isEditing.value ? '保存修改' : '发布歌曲'));

const scoreSummaryText = computed(() => {
  if (noteRows.value.length === 0) {
    return '还没有录入任何音符。';
  }

  const preview = noteRows.value
    .slice(0, 6)
    .map((row) => {
      if (Number(row.degree) === 0) {
        return '—';
      }
      return `${String(row.text || '').trim() || '未填'}-${row.degree}`;
    })
    .join('、');

  return `已录入 ${noteRows.value.length} 行。前几项：${preview}${noteRows.value.length > 6 ? '……' : ''}`;
});

const scoreActionTip = computed(() => (
  isEditing.value
    ? '修改完成后，点击保存修改即可覆盖原歌曲内容。'
    : '录谱完成后，点击发布歌曲即可加入学校歌曲库。'
));

const backingStatusText = computed(() => {
  if (backingFile.value) {
    return `已选择新伴奏文件：${backingFile.value.name}`;
  }
  if (editingSong.value?.backingUrl) {
    return '已存在伴奏文件；若重新选择本地 mp3，将覆盖原文件。';
  }
  return '尚未上传伴奏文件。';
});

const demoStatusText = computed(() => {
  if (demoFile.value) {
    return `已选择新示范文件：${demoFile.value.name}`;
  }
  if (editingSong.value?.demoUrl) {
    return '已存在示范文件；若重新选择本地 mp3，将覆盖原文件。';
  }
  return '尚未上传示范文件。';
});

const scorePreviewText = computed(() => JSON.stringify(buildScorePayload(), null, 2));

function createEmptyNoteRow() {
  noteRowSeed += 1;
  return {
    id: noteRowSeed,
    text: '',
    degree: 1,
    octave: 0,
    beats: '1'
  };
}

function buildDefaultNoteRows() {
  return [
    { ...createEmptyNoteRow(), text: '一' },
    { ...createEmptyNoteRow(), text: '闪', degree: 1, octave: 0, beats: '1' },
    { ...createEmptyNoteRow(), text: '一', degree: 5, octave: 0, beats: '1' }
  ];
}

function buildNoteRowsFromScore(score = []) {
  if (!Array.isArray(score) || score.length === 0) {
    return [createEmptyNoteRow()];
  }

  return score.map((item) => {
    const degree = Number(item?.d ?? 0);
    const isRest = degree === 0;
    return {
      ...createEmptyNoteRow(),
      text: isRest ? '—' : String(item?.t || '').trim(),
      degree,
      octave: isRest ? 0 : Number(item?.o ?? 0),
      beats: String(item?.b ?? 1)
    };
  });
}

function resetSongForm() {
  songMode.value = 'create';
  editingSong.value = null;
  songForm.name = '';
  songForm.bpm = 110;
  songForm.key = 'C';
  songForm.prelude = 4.08;
  songForm.duration = '';
  backingFile.value = null;
  demoFile.value = null;
  fileInputVersion.value += 1;
  previewPanels.value = [];
  scoreDialogVisible.value = false;
  noteRows.value = buildDefaultNoteRows();
}

function fillSongForm(song) {
  songMode.value = 'edit';
  editingSong.value = song;
  songForm.name = song.name || '';
  songForm.bpm = Number(song.bpm || 110);
  songForm.key = song.key || 'C';
  songForm.prelude = Number(song.prelude ?? 4.08);
  songForm.duration = song.duration === null || song.duration === undefined ? '' : String(song.duration);
  backingFile.value = null;
  demoFile.value = null;
  fileInputVersion.value += 1;
  previewPanels.value = [];
  scoreDialogVisible.value = false;
  noteRows.value = buildNoteRowsFromScore(song.score);
}

function ensureRestRowState(row) {
  if (Number(row.degree) === 0) {
    row.text = '—';
    row.octave = 0;
  } else if (row.text === '—') {
    row.text = '';
  }
}

function changeOctave(row, delta) {
  if (Number(row.degree) === 0) {
    row.octave = 0;
    return;
  }

  const nextValue = Number(row.octave || 0) + delta;
  row.octave = Math.max(-2, Math.min(2, nextValue));
}

function addRowAfter(index) {
  noteRows.value.splice(index + 1, 0, createEmptyNoteRow());
}

function copyRow(index) {
  const source = noteRows.value[index];
  noteRows.value.splice(index + 1, 0, {
    ...source,
    id: ++noteRowSeed
  });
}

function removeRow(index) {
  if (noteRows.value.length === 1) {
    noteRows.value.splice(0, 1, createEmptyNoteRow());
    return;
  }
  noteRows.value.splice(index, 1);
}

function moveRow(index, direction) {
  const targetIndex = index + direction;
  if (targetIndex < 0 || targetIndex >= noteRows.value.length) {
    return;
  }
  const [row] = noteRows.value.splice(index, 1);
  noteRows.value.splice(targetIndex, 0, row);
}

function buildScorePayload() {
  return noteRows.value.map((row) => {
    const degree = Number(row.degree);
    const isRest = degree === 0;
    return {
      t: isRest ? '—' : String(row.text || '').trim(),
      d: degree,
      o: isRest ? 0 : Number(row.octave || 0),
      b: Number(row.beats)
    };
  });
}

function validateSongForm() {
  if (!songForm.name || !songForm.bpm || !songForm.key) {
    throw new Error('请完整填写歌曲名称、BPM、调号');
  }

  if (noteRows.value.length === 0) {
    throw new Error('请至少录入一行乐谱');
  }

  const hasInvalidRow = noteRows.value.some((row) => {
    const degree = Number(row.degree);
    const beats = Number(row.beats);
    if (![0, 1, 2, 3, 4, 5, 6, 7].includes(degree)) {
      return true;
    }
    if (!Number.isFinite(beats) || beats <= 0) {
      return true;
    }
    if (degree !== 0 && !String(row.text || '').trim()) {
      return true;
    }
    return false;
  });

  if (hasInvalidRow) {
    throw new Error('请检查乐谱表格：非休止符必须填写歌词/音节，唱名和拍数也必须有效');
  }
}

function buildSongFormData() {
  const formData = new FormData();
  formData.append('name', songForm.name);
  formData.append('bpm', String(songForm.bpm));
  formData.append('key', songForm.key);
  formData.append('prelude', String(songForm.prelude));
  if (songForm.duration !== '') {
    formData.append('duration', String(songForm.duration));
  }
  formData.append('score', JSON.stringify(buildScorePayload()));

  if (!isEditing.value) {
    formData.append('status', '1');
  }

  if (backingFile.value) {
    formData.append('backingFile', backingFile.value);
  }
  if (demoFile.value) {
    formData.append('demoFile', demoFile.value);
  }

  return formData;
}

function formatSongStatus(status) {
  return Number(status) === 1 ? '已发布' : '已隐藏';
}

function isCancelError(error) {
  return error === 'cancel' || error === 'close' || error?.message === 'cancel' || error?.message === 'close';
}

async function loadOverview() {
  loadingOverview.value = true;
  try {
    const data = await teacherApi.getGradeOverview({
      gradeNo: gradeNo.value,
      stageCode: stageCode.value
    });
    overview.value = data.overview || [];
  } catch (error) {
    ElMessage.error(error.message || '加载年级概览失败');
  } finally {
    loadingOverview.value = false;
  }
}

async function loadClassDetail() {
  loadingStudents.value = true;
  try {
    const data = await teacherApi.getClassDetail({
      gradeNo: gradeNo.value,
      classNo: classNo.value,
      stageCode: stageCode.value
    });
    students.value = data.students || [];
  } catch (error) {
    ElMessage.error(error.message || '加载班级明细失败');
  } finally {
    loadingStudents.value = false;
  }
}

async function loadSongs() {
  loadingSongs.value = true;
  try {
    const data = await teacherApi.listSongs();
    songs.value = data.songs || [];
  } catch (error) {
    ElMessage.error(error.message || '加载歌曲列表失败');
  } finally {
    loadingSongs.value = false;
  }
}

async function handleSubmitSong() {
  try {
    validateSongForm();
    const formData = buildSongFormData();

    if (isEditing.value && editingSong.value) {
      await teacherApi.updateSong(editingSong.value.id, formData);
      ElMessage.success('歌曲修改成功');
    } else {
      await teacherApi.createSong(formData);
      ElMessage.success('歌曲已发布，系统已自动生成歌曲编号');
    }

    resetSongForm();
    await loadSongs();
  } catch (error) {
    ElMessage.error(error.message || '歌曲保存失败');
  }
}

function handleEditSong(song) {
  fillSongForm(song);
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function handleToggleSongStatus(song) {
  const nextStatus = Number(song.status) === 1 ? 0 : 1;
  const actionText = nextStatus === 0 ? '隐藏' : '恢复发布';

  try {
    await ElMessageBox.confirm(
      `确定要${actionText}《${song.name}》吗？`,
      `${actionText}歌曲`,
      {
        confirmButtonText: actionText,
        cancelButtonText: '取消',
        type: 'warning'
      }
    );

    await teacherApi.updateSongStatus(song.id, nextStatus);
    ElMessage.success(`歌曲已${actionText}`);

    if (editingSong.value?.id === song.id) {
      editingSong.value = {
        ...editingSong.value,
        status: nextStatus
      };
    }

    await loadSongs();
  } catch (error) {
    if (!isCancelError(error)) {
      ElMessage.error(error.message || `${actionText}歌曲失败`);
    }
  }
}

async function handleDeleteSong(song) {
  try {
    await ElMessageBox.confirm(
      `删除后将从学校歌曲库中移除《${song.name}》，确定继续吗？`,
      '删除歌曲',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    );

    await teacherApi.deleteSong(song.id);
    ElMessage.success('歌曲已删除');

    if (editingSong.value?.id === song.id) {
      resetSongForm();
    }

    await loadSongs();
  } catch (error) {
    if (!isCancelError(error)) {
      ElMessage.error(error.message || '删除歌曲失败');
    }
  }
}

function onPickFile(type, event) {
  const file = event.target.files?.[0] || null;
  if (type === 'backing') {
    backingFile.value = file;
  } else {
    demoFile.value = file;
  }
}

function handleLogout() {
  clearSession();
  router.replace('/login');
}

watch([gradeNo, stageCode], () => {
  loadOverview();
  loadClassDetail();
});

watch(classNo, () => {
  loadClassDetail();
});

onMounted(async () => {
  document.body.classList.add('teacher-page-scrollable');
  resetSongForm();
  await Promise.all([loadOverview(), loadClassDetail(), loadSongs()]);
});

onUnmounted(() => {
  document.body.classList.remove('teacher-page-scrollable');
});
</script>

<template>
  <div class="portal-page">
    <section class="portal-shell glass-panel panel-outline">
      <header class="portal-header">
        <div>
          <p class="eyebrow">教师后台</p>
          <h1>成绩查看与教师出乐谱</h1>
          <p class="subtext">当前登录：{{ session?.user?.displayName || session?.user?.username || '教师' }}</p>
        </div>
        <button @click="handleLogout">退出登录</button>
      </header>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="成绩报表" name="reports">
          <div class="toolbar card-panel">
            <label class="filter-item">
              <span>阶段</span>
              <el-select v-model="stageCode" :teleported="false">
                <el-option v-for="item in stageOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </label>
            <label class="filter-item">
              <span>年级</span>
              <el-select v-model="gradeNo" :teleported="false">
                <el-option v-for="item in 9" :key="item" :label="`${item} 年级`" :value="item" />
              </el-select>
            </label>
            <label class="filter-item">
              <span>班级</span>
              <el-select v-model="classNo" :teleported="false">
                <el-option v-for="item in 15" :key="item" :label="`${item} 班`" :value="item" />
              </el-select>
            </label>
          </div>

          <div class="report-grid">
            <section class="card-panel">
              <div class="section-head">
                <h2>年级平均分概览</h2>
                <button :disabled="loadingOverview" @click="loadOverview">{{ loadingOverview ? '刷新中...' : '刷新概览' }}</button>
              </div>

              <div class="bar-chart">
                <div v-for="item in overview" :key="item.classNo" class="bar-item">
                  <div class="bar-label">班级 {{ item.classNo }}</div>
                  <div class="bar-track">
                    <div
                      class="bar-fill"
                      :style="{ width: `${((item.avgLatestScore || 0) / chartMax) * 100}%` }"
                    ></div>
                  </div>
                  <div class="bar-value">
                    {{ item.avgLatestScore === null ? '--' : item.avgLatestScore.toFixed(2) }}
                  </div>
                </div>
              </div>
            </section>

            <section class="card-panel">
              <div class="section-head">
                <h2>班级成绩明细</h2>
                <button :disabled="loadingStudents" @click="loadClassDetail">{{ loadingStudents ? '刷新中...' : '刷新明细' }}</button>
              </div>

              <el-table :data="students" stripe height="420">
                <el-table-column prop="studentNo" label="学号" min-width="80" />
                <el-table-column prop="displayName" label="学生" min-width="150" />
                <el-table-column label="最近一次" min-width="100">
                  <template #default="{ row }">
                    {{ row.latestScore === null ? '--' : row.latestScore.toFixed(2) }}
                  </template>
                </el-table-column>
                <el-table-column label="最高分" min-width="100">
                  <template #default="{ row }">
                    {{ row.bestScore === null ? '--' : row.bestScore.toFixed(2) }}
                  </template>
                </el-table-column>
                <el-table-column prop="attemptCount" label="次数" min-width="80" />
                <el-table-column prop="latestSongName" label="最近歌曲" min-width="140" />
                <el-table-column prop="lastSubmittedAt" label="最近提交时间" min-width="180" />
              </el-table>
            </section>
          </div>
        </el-tab-pane>

        <el-tab-pane label="教师出乐谱" name="songs">
          <div class="song-grid">
            <section class="card-panel editor-panel">
              <div class="section-head">
                <div>
                  <h2>{{ formTitle }}</h2>
                  <p class="section-tip">{{ formTip }}</p>
                </div>
              </div>

              <div v-if="isEditing && editingSong" class="editing-banner">
                <div>当前编辑编号：{{ editingSong.songCode }}</div>
                <div>当前状态：{{ formatSongStatus(editingSong.status) }}</div>
              </div>

              <div class="form-grid">
                <label class="field">
                  <span>歌曲名称</span>
                  <el-input v-model="songForm.name" placeholder="请输入歌曲名称" />
                </label>

                <div class="double-grid">
                  <label class="field">
                    <span>BPM</span>
                    <el-input-number v-model="songForm.bpm" :min="40" :max="240" />
                  </label>
                  <label class="field">
                    <span>调号</span>
                    <el-input v-model="songForm.key" placeholder="例如 C" />
                  </label>
                </div>

                <div class="double-grid">
                  <label class="field">
                    <span>前奏秒数</span>
                    <el-input-number v-model="songForm.prelude" :min="0" :max="999" :step="0.1" />
                  </label>
                  <label class="field">
                    <span>总时长秒数</span>
                    <el-input v-model="songForm.duration" placeholder="可留空，按乐谱自动推算" />
                  </label>
                </div>

                <div class="audio-tip-box">
                  <div class="audio-tip-title">音频准备说明</div>
                  <p>示范 MP3 与伴奏 MP3 请尽量使用同一版底轨，保证总时长一致、前奏秒数一致。</p>
                  <p>示范版使用完整有人声原唱；伴奏版建议只保留第一句人声提示，后面主要为伴奏，方便学生跟唱。</p>
                  <p>教师后台当前只支持上传本地 mp3 文件，不提供 URL 地址录入。</p>
                </div>

                <div class="double-grid">
                  <label class="field">
                    <span>上传伴奏 mp3</span>
                    <input :key="`backing-${fileInputVersion}`" type="file" accept=".mp3,audio/*" @change="onPickFile('backing', $event)" />
                    <span class="file-name">{{ backingFile?.name || '未选择文件' }}</span>
                  </label>
                  <label class="field">
                    <span>上传示范 mp3</span>
                    <input :key="`demo-${fileInputVersion}`" type="file" accept=".mp3,audio/*" @change="onPickFile('demo', $event)" />
                    <span class="file-name">{{ demoFile?.name || '未选择文件' }}</span>
                  </label>
                </div>

                <div class="upload-status-card">
                  <div class="upload-status-line">伴奏现状：{{ backingStatusText }}</div>
                  <div class="upload-status-line">示范现状：{{ demoStatusText }}</div>
                </div>

                <div class="score-quick-panel">
                  <div>
                    <div class="score-title">逐音乐谱录入</div>
                    <div class="score-subtitle">点击按钮打开弹窗录入，适合老师按乐谱逐行填写。</div>
                  </div>
                  <button class="mini-action" @click="scoreDialogVisible = true">打开录谱弹窗</button>
                </div>

                <div class="score-summary-card">
                  <div class="summary-line">当前状态：{{ scoreSummaryText }}</div>
                  <div class="summary-line">{{ scoreActionTip }}</div>
                </div>
              </div>

              <div class="submit-actions" :class="{ single: !isEditing }">
                <button v-if="isEditing" class="secondary-btn" @click="resetSongForm">取消修改</button>
                <button class="wide-btn" @click="handleSubmitSong">{{ submitButtonText }}</button>
              </div>
            </section>

            <section class="card-panel">
              <div class="section-head">
                <h2>学校歌曲库</h2>
                <button :disabled="loadingSongs" @click="loadSongs">{{ loadingSongs ? '刷新中...' : '刷新歌曲' }}</button>
              </div>

              <el-table :data="songs" stripe height="720">
                <el-table-column prop="songCode" label="编号" min-width="180" />
                <el-table-column prop="name" label="名称" min-width="130" />
                <el-table-column prop="bpm" label="BPM" min-width="80" />
                <el-table-column prop="key" label="调号" min-width="80" />
                <el-table-column prop="creatorName" label="创建教师" min-width="120" />
                <el-table-column label="状态" min-width="80">
                  <template #default="{ row }">
                    {{ formatSongStatus(row.status) }}
                  </template>
                </el-table-column>
                <el-table-column prop="createdAt" label="创建时间" min-width="180" />
                <el-table-column label="操作" min-width="220" fixed="right">
                  <template #default="{ row }">
                    <div v-if="row.canEdit" class="row-actions">
                      <el-button link size="small" @click="handleEditSong(row)">修改</el-button>
                      <el-button link size="small" @click="handleToggleSongStatus(row)">
                        {{ Number(row.status) === 1 ? '隐藏' : '恢复发布' }}
                      </el-button>
                      <el-button link size="small" type="danger" @click="handleDeleteSong(row)">删除</el-button>
                    </div>
                    <span v-else class="readonly-text">只读</span>
                  </template>
                </el-table-column>
              </el-table>
            </section>
          </div>
        </el-tab-pane>
      </el-tabs>

      <el-dialog v-model="scoreDialogVisible" title="逐音乐谱录入" width="1180px">
        <div class="score-editor">
          <div class="score-header">
            <div>
              <div class="score-title">逐音乐谱录入</div>
              <div class="score-subtitle">每一行代表一个音或一个休止。非休止符请填写歌词/音节。</div>
            </div>
            <button class="mini-action" @click="noteRows.push(createEmptyNoteRow())">新增一行</button>
          </div>

          <el-table :data="noteRows" row-key="id" stripe max-height="420">
            <el-table-column label="序号" width="70">
              <template #default="{ $index }">
                {{ $index + 1 }}
              </template>
            </el-table-column>

            <el-table-column label="歌词/音节" min-width="150">
              <template #default="{ row }">
                <el-input
                  v-model="row.text"
                  :disabled="Number(row.degree) === 0"
                  :placeholder="Number(row.degree) === 0 ? '休止符自动记为 —' : '例如：小、星、星'"
                />
              </template>
            </el-table-column>

            <el-table-column label="唱名" width="120">
              <template #default="{ row }">
                <el-select
                  v-model="row.degree"
                  @change="ensureRestRowState(row)"
                >
                  <el-option
                    v-for="item in degreeOptions"
                    :key="item.value"
                    :label="item.label"
                    :value="item.value"
                  />
                </el-select>
              </template>
            </el-table-column>

            <el-table-column label="高低音" width="150">
              <template #default="{ row }">
                <div class="octave-stepper" :class="{ disabled: Number(row.degree) === 0 }">
                  <button
                    type="button"
                    class="step-btn"
                    :disabled="Number(row.degree) === 0 || Number(row.octave) <= -2"
                    @click="changeOctave(row, -1)"
                  >
                    -
                  </button>
                  <div class="octave-value">{{ Number(row.degree) === 0 ? 0 : row.octave }}</div>
                  <button
                    type="button"
                    class="step-btn"
                    :disabled="Number(row.degree) === 0 || Number(row.octave) >= 2"
                    @click="changeOctave(row, 1)"
                  >
                    +
                  </button>
                </div>
              </template>
            </el-table-column>

            <el-table-column label="时值(拍)" width="150">
              <template #default="{ row }">
                <el-select
                  v-model="row.beats"
                  filterable
                  allow-create
                  default-first-option
                >
                  <el-option v-for="item in beatOptions" :key="item" :label="item" :value="item" />
                </el-select>
              </template>
            </el-table-column>

            <el-table-column label="操作" min-width="220">
              <template #default="{ $index }">
                <div class="row-actions">
                  <el-button link size="small" @click="addRowAfter($index)">新增下一行</el-button>
                  <el-button link size="small" @click="copyRow($index)">复制</el-button>
                  <el-button link size="small" @click="moveRow($index, -1)">上移</el-button>
                  <el-button link size="small" @click="moveRow($index, 1)">下移</el-button>
                  <el-button link size="small" type="danger" @click="removeRow($index)">删除</el-button>
                </div>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <el-collapse v-model="previewPanels" class="json-preview">
          <el-collapse-item name="preview" title="查看生成的 JSON 预览（只读）">
            <pre>{{ scorePreviewText }}</pre>
          </el-collapse-item>
        </el-collapse>

        <template #footer>
          <div class="dialog-actions">
            <button class="secondary-btn" @click="scoreDialogVisible = false">完成录谱并关闭</button>
          </div>
        </template>
      </el-dialog>
    </section>
  </div>
</template>

<style scoped>
:global(body.teacher-page-scrollable) {
  overflow-y: auto;
  overflow-x: hidden;
  display: block;
}

.portal-page {
  min-height: 100vh;
  padding: 22px;
  box-sizing: border-box;
}

.portal-shell {
  min-height: calc(100vh - 44px);
  padding: 24px;
  box-sizing: border-box;
}

.portal-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  margin-bottom: 16px;
}

.portal-header h1 {
  margin: 6px 0 8px;
}

.eyebrow {
  margin: 0;
  color: #4cc9f0;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-size: 0.82rem;
}

.subtext {
  margin: 0;
  color: #9bb0d3;
}

.toolbar {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 220px));
  gap: 14px;
  margin-bottom: 18px;
}

.filter-item,
.field {
  display: grid;
  gap: 8px;
}

.filter-item span,
.field span {
  color: #9bb0d3;
}

.report-grid,
.song-grid {
  display: grid;
  grid-template-columns: minmax(420px, 760px) minmax(0, 1fr);
  gap: 18px;
}

.card-panel {
  background: rgba(6, 11, 28, 0.55);
  border: 1px solid rgba(76, 201, 240, 0.14);
  border-radius: 18px;
  padding: 18px;
}

.editor-panel {
  min-width: 0;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.section-head h2,
.card-panel h2 {
  margin: 0;
}

.section-tip {
  margin: 6px 0 0;
  color: #9bb0d3;
  font-size: 0.9rem;
}

.editing-banner {
  display: grid;
  gap: 6px;
  margin-bottom: 14px;
  padding: 12px 14px;
  border-radius: 14px;
  border: 1px solid rgba(255, 77, 141, 0.2);
  background: rgba(255, 77, 141, 0.08);
  color: #f6d8e5;
}

.bar-chart {
  display: grid;
  gap: 12px;
}

.bar-item {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr) 72px;
  gap: 10px;
  align-items: center;
}

.bar-label,
.bar-value {
  color: #dce8ff;
  font-size: 0.9rem;
}

.bar-track {
  height: 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.06);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #4cc9f0, #ff4d8d);
}

.form-grid {
  display: grid;
  gap: 14px;
}

.double-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.audio-tip-box {
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid rgba(76, 201, 240, 0.2);
  background: rgba(76, 201, 240, 0.08);
}

.audio-tip-title {
  font-weight: 700;
  color: #dff4ff;
  margin-bottom: 8px;
}

.audio-tip-box p {
  margin: 0 0 6px;
  color: #c8d9f4;
  line-height: 1.6;
}

.audio-tip-box p:last-child {
  margin-bottom: 0;
}

.file-name {
  color: #8fa7d1;
  font-size: 0.82rem;
}

.upload-status-card {
  display: grid;
  gap: 8px;
  padding: 12px 14px;
  border-radius: 14px;
  border: 1px solid rgba(76, 201, 240, 0.14);
  background: rgba(255, 255, 255, 0.03);
}

.upload-status-line {
  color: #c8d9f4;
  line-height: 1.6;
}

:deep(.el-dialog__body),
:deep(.el-table),
:deep(.el-table__body-wrapper) {
  overflow: visible;
}

.octave-stepper {
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) 36px;
  align-items: center;
  width: 100%;
  border: 1px solid rgba(76, 201, 240, 0.26);
  border-radius: 10px;
  overflow: hidden;
  background: #101935;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.03);
}

.octave-stepper.disabled {
  opacity: 1;
  background: #0d152c;
}

.step-btn {
  margin: 0;
  border-radius: 0;
  min-height: 34px;
  padding: 0;
  box-shadow: none;
  background: linear-gradient(135deg, #7f5af0, #ff4d8d);
  color: #ffffff;
  font-size: 1rem;
  border: none;
}

.step-btn:hover {
  box-shadow: none;
  filter: brightness(1.06);
}

.step-btn:disabled {
  background: #24314f;
  color: #7f93bb;
  opacity: 1;
}

.octave-value {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 34px;
  color: #e8f0ff;
  background: #101935;
  border-left: 1px solid rgba(76, 201, 240, 0.16);
  border-right: 1px solid rgba(76, 201, 240, 0.16);
  font-weight: 700;
}

.score-editor {
  display: grid;
  gap: 12px;
}

.score-quick-panel {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid rgba(76, 201, 240, 0.16);
  background: rgba(255, 255, 255, 0.03);
}

.score-summary-card {
  display: grid;
  gap: 8px;
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.02);
}

.summary-line {
  color: #c8d9f4;
  line-height: 1.6;
}

.score-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.score-title {
  font-size: 1rem;
  font-weight: 700;
}

.score-subtitle {
  margin-top: 4px;
  color: #8fa7d1;
  font-size: 0.88rem;
}

.mini-action {
  padding: 8px 12px;
  font-size: 0.85rem;
  margin: 0;
}

.row-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.json-preview :deep(pre) {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  color: #d9ecff;
}

.submit-actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.submit-actions.single {
  grid-template-columns: 1fr;
}

.wide-btn,
.secondary-btn {
  padding: 12px 18px;
}

input[type='file'] {
  color: #dbe9ff;
}

.dialog-actions {
  display: flex;
  justify-content: flex-end;
}

.readonly-text {
  color: #8fa7d1;
  font-size: 0.88rem;
}

@media (max-width: 1280px) {
  .report-grid,
  .song-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .toolbar,
  .double-grid,
  .score-header,
  .submit-actions {
    grid-template-columns: 1fr;
    display: grid;
  }

  .score-quick-panel {
    display: grid;
  }
}
</style>
