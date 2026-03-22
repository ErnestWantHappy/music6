import { getDb } from '../../config/db.js';
import { env } from '../../config/env.js';

function formatDatePart(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  const hours = String(date.getHours()).padStart(2, '0');
  const minutes = String(date.getMinutes()).padStart(2, '0');
  const seconds = String(date.getSeconds()).padStart(2, '0');
  return `${year}${month}${day}${hours}${minutes}${seconds}`;
}

function generateSongCode(teacherId) {
  const timestamp = formatDatePart(new Date());
  const randomPart = Math.random().toString(36).slice(2, 6).toUpperCase().padEnd(4, 'X');
  return `song_${teacherId}_${timestamp}_${randomPart}`;
}

function createHttpError(message, statusCode) {
  const error = new Error(message);
  error.statusCode = statusCode;
  return error;
}

function normalizeSongRow(row, currentTeacherId = null) {
  return {
    id: row.id,
    songCode: row.song_code,
    name: row.name,
    bpm: row.bpm,
    key: row.song_key,
    prelude: Number(row.prelude_seconds),
    duration: row.duration_seconds === null ? null : Number(row.duration_seconds),
    backingUrl: row.backing_url,
    demoUrl: row.demo_url,
    score: typeof row.score_json === 'string' ? JSON.parse(row.score_json) : row.score_json,
    status: Number(row.status),
    creatorId: row.created_by_teacher_id === null ? null : Number(row.created_by_teacher_id),
    creatorName: row.creator_name || '未知教师',
    canEdit: currentTeacherId === null ? false : Number(row.created_by_teacher_id) === Number(currentTeacherId),
    createdAt: row.created_at
  };
}

async function getSongRowById(songId) {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT
        s.*,
        t.display_name AS creator_name
      FROM songs s
      LEFT JOIN teachers t ON t.id = s.created_by_teacher_id
      WHERE s.id = ?
      LIMIT 1
    `,
    [songId]
  );
  return rows[0] || null;
}

async function getOwnedSongRow({ teacherId, songId }) {
  const row = await getSongRowById(songId);
  if (!row) {
    throw createHttpError('歌曲不存在', 404);
  }
  if (Number(row.created_by_teacher_id) !== Number(teacherId)) {
    throw createHttpError('只能操作自己创建的歌曲', 403);
  }
  return row;
}

export async function listSchoolSongs({ teacherId }) {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT
        s.*,
        t.display_name AS creator_name
      FROM songs s
      LEFT JOIN teachers t ON t.id = s.created_by_teacher_id
      ORDER BY s.id DESC
    `,
    []
  );
  return rows.map((row) => normalizeSongRow(row, teacherId));
}

export async function listPublishedSongs() {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT
        s.*,
        t.display_name AS creator_name
      FROM songs s
      LEFT JOIN teachers t ON t.id = s.created_by_teacher_id
      WHERE s.status = 1
      ORDER BY s.id DESC
    `
  );
  return rows.map((row) => normalizeSongRow(row));
}

export async function createSong({ teacherId, payload }) {
  const db = getDb();
  const songCode = generateSongCode(teacherId);
  const [result] = await db.execute(
    `
      INSERT INTO songs (
        song_code,
        name,
        bpm,
        song_key,
        prelude_seconds,
        duration_seconds,
        backing_url,
        demo_url,
        score_json,
        status,
        created_by_teacher_id
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `,
    [
      songCode,
      payload.name,
      payload.bpm,
      payload.key,
      payload.prelude,
      payload.duration,
      payload.backingUrl,
      payload.demoUrl,
      JSON.stringify(payload.score),
      1,
      teacherId
    ]
  );

  const row = await getSongRowById(result.insertId);
  return normalizeSongRow(row, teacherId);
}

export async function updateSong({ teacherId, songId, payload }) {
  const db = getDb();
  const current = await getOwnedSongRow({ teacherId, songId });

  await db.execute(
    `
      UPDATE songs
      SET
        name = ?,
        bpm = ?,
        song_key = ?,
        prelude_seconds = ?,
        duration_seconds = ?,
        backing_url = ?,
        demo_url = ?,
        score_json = ?,
        updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `,
    [
      payload.name,
      payload.bpm,
      payload.key,
      payload.prelude,
      payload.duration,
      payload.backingUrl ?? current.backing_url,
      payload.demoUrl ?? current.demo_url,
      JSON.stringify(payload.score),
      songId
    ]
  );

  const row = await getSongRowById(songId);
  return normalizeSongRow(row, teacherId);
}

export async function updateSongStatus({ teacherId, songId, status }) {
  const db = getDb();
  await getOwnedSongRow({ teacherId, songId });

  await db.execute(
    `
      UPDATE songs
      SET
        status = ?,
        updated_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `,
    [status === 0 ? 0 : 1, songId]
  );

  const row = await getSongRowById(songId);
  return normalizeSongRow(row, teacherId);
}

export async function deleteSong({ teacherId, songId }) {
  const db = getDb();
  await getOwnedSongRow({ teacherId, songId });
  await db.execute('DELETE FROM songs WHERE id = ?', [songId]);
}

export function toPublicFileUrl(filename) {
  if (!filename) {
    return null;
  }
  return `${env.publicBaseUrl}/uploads/${filename}`;
}
