import crypto from 'crypto';
import { env } from '../config/env.js';

function toBase64Url(input) {
  return Buffer.from(input)
    .toString('base64')
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/g, '');
}

function fromBase64Url(input) {
  const padded = input.padEnd(Math.ceil(input.length / 4) * 4, '=').replace(/-/g, '+').replace(/_/g, '/');
  return Buffer.from(padded, 'base64').toString('utf8');
}

export function signToken(payload, expiresInSeconds = 60 * 60 * 12) {
  const header = { alg: 'HS256', typ: 'JWT' };
  const body = {
    ...payload,
    exp: Math.floor(Date.now() / 1000) + expiresInSeconds
  };
  const headerPart = toBase64Url(JSON.stringify(header));
  const payloadPart = toBase64Url(JSON.stringify(body));
  const data = `${headerPart}.${payloadPart}`;
  const signature = crypto
    .createHmac('sha256', env.tokenSecret)
    .update(data)
    .digest('base64')
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/g, '');
  return `${data}.${signature}`;
}

export function verifyToken(token) {
  if (!token) {
    throw new Error('缺少令牌');
  }
  const parts = token.split('.');
  if (parts.length !== 3) {
    throw new Error('令牌格式无效');
  }
  const [headerPart, payloadPart, signature] = parts;
  const data = `${headerPart}.${payloadPart}`;
  const expected = crypto
    .createHmac('sha256', env.tokenSecret)
    .update(data)
    .digest('base64')
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/g, '');
  if (signature !== expected) {
    throw new Error('令牌签名无效');
  }
  const payload = JSON.parse(fromBase64Url(payloadPart));
  if (!payload.exp || payload.exp < Math.floor(Date.now() / 1000)) {
    throw new Error('令牌已过期');
  }
  return payload;
}
