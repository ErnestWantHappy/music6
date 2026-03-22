import { Router } from 'express';
import { authorize } from '../../middleware/auth.js';
import { fail, ok } from '../../utils/http.js';
import { saveStudentScore } from './service.js';

const router = Router();

router.post('/', authorize('student'), async (req, res) => {
  try {
    const {
      stageCode,
      scoreValue,
      rating,
      songOrigin,
      systemSongId,
      teacherSongId,
      songNameSnapshot,
      detailJson
    } = req.body;

    if (!['stage1', 'stage2', 'stage3'].includes(stageCode)) {
      return fail(res, '阶段代码无效');
    }

    const numericScore = Number(scoreValue);
    if (!Number.isFinite(numericScore) || numericScore < 0 || numericScore > 100) {
      return fail(res, '分数必须在 0 到 100 之间');
    }

    const result = await saveStudentScore({
      studentId: req.auth.userId,
      stageCode,
      scoreValue: numericScore,
      rating,
      songOrigin,
      systemSongId,
      teacherSongId,
      songNameSnapshot,
      detailJson
    });

    return ok(res, result, '成绩保存成功', 201);
  } catch (error) {
    return fail(res, error.message, 500);
  }
});

export default router;
