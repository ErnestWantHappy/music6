import { Router } from 'express';
import { authorize } from '../../middleware/auth.js';
import { fail, ok } from '../../utils/http.js';
import { getClassDetail, getGradeOverview } from './service.js';

const router = Router();

router.get('/grade-overview', authorize('teacher'), async (req, res) => {
  try {
    const gradeNo = Number(req.query.gradeNo);
    const stageCode = String(req.query.stageCode || '');
    if (!gradeNo || !['stage1', 'stage2', 'stage3'].includes(stageCode)) {
      return fail(res, '请提供有效的年级和阶段');
    }
    const overview = await getGradeOverview({ gradeNo, stageCode });
    return ok(res, { overview });
  } catch (error) {
    return fail(res, error.message, 500);
  }
});

router.get('/class-detail', authorize('teacher'), async (req, res) => {
  try {
    const gradeNo = Number(req.query.gradeNo);
    const classNo = Number(req.query.classNo);
    const stageCode = String(req.query.stageCode || '');
    if (!gradeNo || !classNo || !['stage1', 'stage2', 'stage3'].includes(stageCode)) {
      return fail(res, '请提供有效的年级、班级和阶段');
    }
    const students = await getClassDetail({ gradeNo, classNo, stageCode });
    return ok(res, { students });
  } catch (error) {
    return fail(res, error.message, 500);
  }
});

export default router;
