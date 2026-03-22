import cors from 'cors';
import express from 'express';
import authRoutes from './modules/auth/routes.js';
import adminRoutes from './modules/admin/routes.js';
import healthRoutes from './modules/health/routes.js';
import reportRoutes from './modules/reports/routes.js';
import scoreRoutes from './modules/scores/routes.js';
import { uploadsDir } from './config/paths.js';
import { publicSongRouter, teacherSongRouter } from './modules/songs/routes.js';
import { authenticate } from './middleware/auth.js';
import { fail } from './utils/http.js';

const app = express();

app.use(cors());
app.use(express.json({ limit: '2mb' }));
app.use(express.urlencoded({ extended: true }));
app.use('/uploads', express.static(uploadsDir));

app.use('/api/health', healthRoutes);
app.use('/api/auth', authRoutes);
app.use('/api/public/songs', publicSongRouter);
app.use('/api', authenticate);
app.use('/api/admin', adminRoutes);
app.use('/api/scores', scoreRoutes);
app.use('/api/teacher/reports', reportRoutes);
app.use('/api/teacher/songs', teacherSongRouter);

app.use((req, res) => fail(res, '接口不存在', 404));

app.use((error, req, res, next) => fail(res, error.message || '服务器内部错误', 500));

export default app;
