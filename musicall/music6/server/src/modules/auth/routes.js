import { Router } from 'express';
import { fail, ok } from '../../utils/http.js';
import { loginAdmin, loginStaff, loginStudent, loginTeacher } from './service.js';

const router = Router();

router.post('/student/login', async (req, res) => {
  try {
    const gradeNo = Number(req.body.gradeNo);
    const classNo = Number(req.body.classNo);
    const studentNo = Number(req.body.studentNo);
    if (!gradeNo || !classNo || !studentNo) {
      return fail(res, '请选择完整的年级、班级、学号');
    }
    const session = await loginStudent({ gradeNo, classNo, studentNo });
    return ok(res, session, '学生登录成功');
  } catch (error) {
    return fail(res, error.message);
  }
});

router.post('/teacher/login', async (req, res) => {
  try {
    const { username, password } = req.body;
    if (!username || !password) {
      return fail(res, '请输入教师账号和密码');
    }
    const session = await loginTeacher({ username, password });
    return ok(res, session, '教师登录成功');
  } catch (error) {
    return fail(res, error.message);
  }
});

router.post('/admin/login', async (req, res) => {
  try {
    const { username, password } = req.body;
    if (!username || !password) {
      return fail(res, '请输入管理员账号和密码');
    }
    const session = await loginAdmin({ username, password });
    return ok(res, session, '管理员登录成功');
  } catch (error) {
    return fail(res, error.message);
  }
});

router.post('/staff/login', async (req, res) => {
  try {
    const { username, password } = req.body;
    if (!username || !password) {
      return fail(res, '请输入账号和密码');
    }
    const session = await loginStaff({ username, password });
    return ok(res, session, '登录成功');
  } catch (error) {
    return fail(res, error.message);
  }
});

export default router;
