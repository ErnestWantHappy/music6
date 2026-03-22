import dotenv from 'dotenv';

dotenv.config();

function toNumber(value, fallback) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export const env = {
  port: toNumber(process.env.PORT, 5010),
  dbHost: process.env.DB_HOST || '127.0.0.1',
  dbPort: toNumber(process.env.DB_PORT, 3306),
  dbUser: process.env.DB_USER || 'root',
  dbPassword: process.env.DB_PASSWORD || '',
  dbName: process.env.DB_NAME || 'music6',
  tokenSecret: process.env.TOKEN_SECRET || 'music6_token_secret_20260321',
  publicBaseUrl: process.env.PUBLIC_BASE_URL || `http://localhost:${toNumber(process.env.PORT, 5010)}`
};
