import { Router } from 'express';
import multer from 'multer';
import { uploadsDir } from '../../config/paths.js';
import { authorize } from '../../middleware/auth.js';
import { fail, ok } from '../../utils/http.js';
import {
  createSong,
  deleteSong,
  listPublishedSongs,
  listSchoolSongs,
  toPublicFileUrl,
  updateSong,
  updateSongStatus
} from './service.js';

export const teacherSongRouter = Router();
export const publicSongRouter = Router();

const storage = multer.diskStorage({
  destination(req, file, cb) {
    cb(null, uploadsDir);
  },
  filename(req, file, cb) {
    const ext = file.originalname?.includes('.') ? `.${file.originalname.split('.').pop()}` : '';
    const safeName = `${Date.now()}-${Math.random().toString(16).slice(2)}${ext}`;
    cb(null, safeName);
  }
});

const upload = multer({
  storage
});

function parseSongPayload(req) {
  let score;
  try {
    score = JSON.parse(req.body.score || '[]');
  } catch (error) {
    throw new Error('乐谱 JSON 解析失败');
  }

  if (!Array.isArray(score) || score.length === 0) {
    throw new Error('乐谱数据不能为空');
  }

  const backingFile = req.files?.backingFile?.[0];
  const demoFile = req.files?.demoFile?.[0];

  return {
    name: String(req.body.name || '').trim(),
    bpm: Number(req.body.bpm),
    key: String(req.body.key || '').trim(),
    prelude: Number(req.body.prelude || 0),
    duration: req.body.duration ? Number(req.body.duration) : null,
    backingUrl: backingFile ? toPublicFileUrl(backingFile.filename) : String(req.body.backingUrl || '').trim() || null,
    demoUrl: demoFile ? toPublicFileUrl(demoFile.filename) : String(req.body.demoUrl || '').trim() || null,
    score,
    status: Number(req.body.status ?? 1) === 0 ? 0 : 1
  };
}

teacherSongRouter.get('/', authorize('teacher'), async (req, res) => {
  try {
    const songs = await listSchoolSongs({ teacherId: req.auth.userId });
    return ok(res, { songs });
  } catch (error) {
    return fail(res, error.message, error.statusCode || 500);
  }
});

teacherSongRouter.post(
  '/',
  authorize('teacher'),
  upload.fields([
    { name: 'backingFile', maxCount: 1 },
    { name: 'demoFile', maxCount: 1 }
  ]),
  async (req, res) => {
    try {
      const payload = parseSongPayload(req);
      if (!payload.name || !payload.bpm || !payload.key) {
        return fail(res, '歌曲名称、BPM、调号不能为空');
      }
      const song = await createSong({
        teacherId: req.auth.userId,
        payload: {
          ...payload,
          status: 1
        }
      });
      return ok(res, { song }, '歌曲创建成功', 201);
    } catch (error) {
      return fail(res, error.message, error.statusCode || 500);
    }
  }
);

teacherSongRouter.put(
  '/:id',
  authorize('teacher'),
  upload.fields([
    { name: 'backingFile', maxCount: 1 },
    { name: 'demoFile', maxCount: 1 }
  ]),
  async (req, res) => {
    try {
      const payload = parseSongPayload(req);
      if (!payload.name || !payload.bpm || !payload.key) {
        return fail(res, '歌曲名称、BPM、调号不能为空');
      }
      const song = await updateSong({
        teacherId: req.auth.userId,
        songId: Number(req.params.id),
        payload
      });
      return ok(res, { song }, '歌曲修改成功');
    } catch (error) {
      return fail(res, error.message, error.statusCode || 500);
    }
  }
);

teacherSongRouter.patch('/:id/status', authorize('teacher'), async (req, res) => {
  try {
    const song = await updateSongStatus({
      teacherId: req.auth.userId,
      songId: Number(req.params.id),
      status: Number(req.body?.status ?? 1)
    });
    return ok(res, { song }, '歌曲状态更新成功');
  } catch (error) {
    return fail(res, error.message, error.statusCode || 500);
  }
});

teacherSongRouter.delete('/:id', authorize('teacher'), async (req, res) => {
  try {
    await deleteSong({
      teacherId: req.auth.userId,
      songId: Number(req.params.id)
    });
    return ok(res, {}, '歌曲删除成功');
  } catch (error) {
    return fail(res, error.message, error.statusCode || 500);
  }
});

publicSongRouter.get('/', async (req, res) => {
  try {
    const songs = await listPublishedSongs();
    return ok(res, { songs });
  } catch (error) {
    return fail(res, error.message, 500);
  }
});
