import { publicApi } from './api';
import { songLibrary } from '../utils/songData';

function normalizeSystemSong(song) {
  return {
    source: 'system',
    optionValue: `system:${song.id}`,
    teacherSongId: null,
    song: { ...song }
  };
}

function normalizeTeacherSong(song) {
  return {
    source: 'teacher',
    optionValue: `teacher:${song.id}`,
    teacherSongId: song.id,
    song: {
      id: song.songCode,
      name: song.name,
      bpm: song.bpm,
      key: song.key,
      prelude: song.prelude,
      duration: song.duration ?? undefined,
      backingUrl: song.backingUrl,
      demoUrl: song.demoUrl,
      score: song.score
    }
  };
}

export async function loadStudentSongCatalog() {
  const defaults = songLibrary.map(normalizeSystemSong);
  try {
    const data = await publicApi.listPublishedSongs();
    const teacherSongs = (data.songs || []).map(normalizeTeacherSong);
    return [...defaults, ...teacherSongs];
  } catch (error) {
    return defaults;
  }
}
