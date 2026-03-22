import { getDb } from '../../config/db.js';

export async function saveStudentScore(payload) {
  const db = getDb();
  const params = [
    payload.studentId,
    payload.stageCode,
    payload.scoreValue,
    payload.rating || null,
    payload.songOrigin || 'system',
    payload.systemSongId || null,
    payload.teacherSongId || null,
    payload.songNameSnapshot || null,
    payload.detailJson ? JSON.stringify(payload.detailJson) : null
  ];

  const [result] = await db.execute(
    `
      INSERT INTO student_scores (
        student_id,
        stage_code,
        score_value,
        rating,
        song_origin,
        system_song_id,
        teacher_song_id,
        song_name_snapshot,
        detail_json
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `,
    params
  );

  return {
    id: result.insertId
  };
}
