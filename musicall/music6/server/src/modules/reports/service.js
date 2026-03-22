import { getDb } from '../../config/db.js';

export async function getGradeOverview({ gradeNo, stageCode }) {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT
        s.class_no AS classNo,
        COUNT(s.id) AS studentCount,
        COUNT(latest.student_id) AS scoredStudentCount,
        ROUND(AVG(latest.score_value), 2) AS avgLatestScore
      FROM students s
      LEFT JOIN (
        SELECT ss.student_id, ss.score_value
        FROM student_scores ss
        INNER JOIN (
          SELECT student_id, MAX(id) AS max_id
          FROM student_scores
          WHERE stage_code = ?
          GROUP BY student_id
        ) latest ON latest.max_id = ss.id
      ) latest ON latest.student_id = s.id
      WHERE s.grade_no = ?
      GROUP BY s.class_no
      ORDER BY s.class_no
    `,
    [stageCode, gradeNo]
  );

  return rows.map((item) => ({
    classNo: item.classNo,
    studentCount: Number(item.studentCount) || 0,
    scoredStudentCount: Number(item.scoredStudentCount) || 0,
    avgLatestScore: item.avgLatestScore === null ? null : Number(item.avgLatestScore)
  }));
}

export async function getClassDetail({ gradeNo, classNo, stageCode }) {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT
        s.id AS studentId,
        s.grade_no AS gradeNo,
        s.class_no AS classNo,
        s.student_no AS studentNo,
        s.display_name AS displayName,
        latest.score_value AS latestScore,
        latest.song_name_snapshot AS latestSongName,
        latest.submitted_at AS lastSubmittedAt,
        stats.best_score AS bestScore,
        stats.attempt_count AS attemptCount
      FROM students s
      LEFT JOIN (
        SELECT ss.student_id, ss.score_value, ss.song_name_snapshot, ss.submitted_at
        FROM student_scores ss
        INNER JOIN (
          SELECT student_id, MAX(id) AS max_id
          FROM student_scores
          WHERE stage_code = ?
          GROUP BY student_id
        ) latest ON latest.max_id = ss.id
      ) latest ON latest.student_id = s.id
      LEFT JOIN (
        SELECT
          student_id,
          ROUND(MAX(score_value), 2) AS best_score,
          COUNT(*) AS attempt_count
        FROM student_scores
        WHERE stage_code = ?
        GROUP BY student_id
      ) stats ON stats.student_id = s.id
      WHERE s.grade_no = ? AND s.class_no = ?
      ORDER BY s.student_no
    `,
    [stageCode, stageCode, gradeNo, classNo]
  );

  return rows.map((item) => ({
    studentId: item.studentId,
    gradeNo: item.gradeNo,
    classNo: item.classNo,
    studentNo: item.studentNo,
    displayName: item.displayName,
    latestScore: item.latestScore === null ? null : Number(item.latestScore),
    bestScore: item.bestScore === null ? null : Number(item.bestScore),
    attemptCount: Number(item.attemptCount) || 0,
    lastSubmittedAt: item.lastSubmittedAt || null,
    latestSongName: item.latestSongName || ''
  }));
}
