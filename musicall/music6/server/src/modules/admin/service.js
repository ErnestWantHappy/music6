import { getDb } from '../../config/db.js';
import { createPasswordHash } from '../../utils/password.js';

export async function listTeachers() {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT t.id, t.username, t.display_name, t.status, t.created_at,
             a.display_name AS creator_name
      FROM teachers t
      LEFT JOIN admins a ON a.id = t.created_by_admin_id
      ORDER BY t.id DESC
    `
  );

  return rows.map((item) => ({
    id: item.id,
    username: item.username,
    displayName: item.display_name,
    status: Number(item.status),
    createdAt: item.created_at,
    creatorName: item.creator_name || '系统'
  }));
}

export async function createTeacher({ username, displayName, password, adminId }) {
  const db = getDb();
  const [adminRows] = await db.execute(
    `
      SELECT id
      FROM admins
      WHERE username = ?
      LIMIT 1
    `,
    [username]
  );

  if (adminRows[0]) {
    throw new Error('该账号名已被管理员占用');
  }

  const [teacherRows] = await db.execute(
    `
      SELECT id
      FROM teachers
      WHERE username = ?
      LIMIT 1
    `,
    [username]
  );

  if (teacherRows[0]) {
    throw new Error('教师账号已存在');
  }

  const { salt, hash } = createPasswordHash(password);

  const [result] = await db.execute(
    `
      INSERT INTO teachers (
        username, display_name, password_salt, password_hash, status, created_by_admin_id
      ) VALUES (?, ?, ?, ?, 1, ?)
    `,
    [username, displayName, salt, hash, adminId]
  );

  return {
    id: result.insertId,
    username,
    displayName,
    status: 1
  };
}
