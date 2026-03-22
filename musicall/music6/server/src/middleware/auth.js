import { fail } from '../utils/http.js';
import { verifyToken } from '../utils/token.js';

export function authenticate(req, res, next) {
  try {
    const header = req.headers.authorization || '';
    const token = header.startsWith('Bearer ') ? header.slice(7) : '';
    const payload = verifyToken(token);
    req.auth = payload;
    next();
  } catch (error) {
    return fail(res, error.message || '未登录', 401);
  }
}

export function authorize(...roles) {
  return (req, res, next) => {
    if (!req.auth) {
      return fail(res, '未登录', 401);
    }
    if (!roles.includes(req.auth.role)) {
      return fail(res, '无权访问该资源', 403);
    }
    next();
  };
}
