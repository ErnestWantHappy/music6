import { getDb } from '../../config/db.js';
import { verifyPassword } from '../../utils/password.js';
import { signToken } from '../../utils/token.js';

function buildSession(role, user) {
  const token = signToken({
    role,
    userId: user.id
  });

  return {
    token,
    role,
    user: user.profile
  };
}

export async function loginStudent({ gradeNo, classNo, studentNo }) {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT id, grade_no, class_no, student_no, display_name
      FROM students
      WHERE grade_no = ? AND class_no = ? AND student_no = ? AND status = 1
      LIMIT 1
    `,
    [gradeNo, classNo, studentNo]
  );

  const student = rows[0];
  if (!student) {
    throw new Error('未找到对应学生信息');
  }

  return buildSession('student', {
    id: student.id,
    profile: {
      id: student.id,
      displayName: student.display_name,
      gradeNo: student.grade_no,
      classNo: student.class_no,
      studentNo: student.student_no
    }
  });
}

async function loginWithPassword(role, tableName, username, password) {
  const db = getDb();
  const [rows] = await db.execute(
    `
      SELECT id, username, display_name, password_salt, password_hash, status
      FROM ${tableName}
      WHERE username = ?
      LIMIT 1
    `,
    [username]
  );

  const user = rows[0];
  if (!user || Number(user.status) !== 1) {
    throw new Error('账号不存在或已停用');
  }

  const passed = verifyPassword(password, user.password_salt, user.password_hash);
  if (!passed) {
    throw new Error('账号或密码错误');
  }

  return buildSession(role, {
    id: user.id,
    profile: {
      id: user.id,
      username: user.username,
      displayName: user.display_name
    }
  });
}

export function loginTeacher(payload) {
  return loginWithPassword('teacher', 'teachers', payload.username, payload.password);
}

export function loginAdmin(payload) {
  return loginWithPassword('admin', 'admins', payload.username, payload.password);
}

export async function loginStaff({ username, password }) {
  const db = getDb();

  const [adminRows] = await db.execute(
    `
      SELECT id, username, display_name, password_salt, password_hash, status
      FROM admins
      WHERE username = ?
      LIMIT 1
    `,
    [username]
  );

  const admin = adminRows[0];
  if (admin) {
    if (Number(admin.status) !== 1) {
      throw new Error('账号不存在或已停用');
    }

    const passed = verifyPassword(password, admin.password_salt, admin.password_hash);
    if (!passed) {
      throw new Error('账号或密码错误');
    }

    return buildSession('admin', {
      id: admin.id,
      profile: {
        id: admin.id,
        username: admin.username,
        displayName: admin.display_name
      }
    });
  }

  return loginTeacher({ username, password });
}
