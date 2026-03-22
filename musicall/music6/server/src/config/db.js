import mysql from 'mysql2/promise';
import { env } from './env.js';

let pool;

export function getDb() {
  if (!pool) {
    pool = mysql.createPool({
      host: env.dbHost,
      port: env.dbPort,
      user: env.dbUser,
      password: env.dbPassword,
      database: env.dbName,
      charset: 'utf8mb4',
      waitForConnections: true,
      connectionLimit: 10,
      namedPlaceholders: true
    });
  }
  return pool;
}

export async function pingDb() {
  const db = getDb();
  const [rows] = await db.query('SELECT 1 AS ok');
  return rows[0]?.ok === 1;
}
