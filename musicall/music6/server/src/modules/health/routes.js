import { Router } from 'express';
import { pingDb } from '../../config/db.js';
import { ok, fail } from '../../utils/http.js';

const router = Router();

router.get('/', async (req, res) => {
  try {
    const dbConnected = await pingDb();
    return ok(res, {
      service: 'music6-server',
      dbConnected,
      now: new Date().toISOString()
    });
  } catch (error) {
    return fail(res, error.message || '数据库连接失败', 500);
  }
});

export default router;
