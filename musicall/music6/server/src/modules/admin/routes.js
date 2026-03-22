import { Router } from 'express';
import { authorize } from '../../middleware/auth.js';
import { fail, ok } from '../../utils/http.js';
import { createTeacher, listTeachers } from './service.js';

const router = Router();

router.get('/teachers', authorize('admin'), async (req, res) => {
  try {
    const teachers = await listTeachers();
    return ok(res, { teachers });
  } catch (error) {
    return fail(res, error.message, 500);
  }
});

router.post('/teachers', authorize('admin'), async (req, res) => {
  try {
    const { username, password, displayName } = req.body;
    if (!username || !password || !displayName) {
      return fail(res, '请完整填写教师账号、姓名和密码');
    }
    const teacher = await createTeacher({
      username,
      password,
      displayName,
      adminId: req.auth.userId
    });
    return ok(res, { teacher }, '教师账号创建成功', 201);
  } catch (error) {
    const message = String(error.message || '');
    if (message.includes('Duplicate entry')) {
      return fail(res, '教师账号已存在');
    }
    return fail(res, error.message, 400);
  }
});

export default router;
