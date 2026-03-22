export function clampScore(score) {
  const numeric = Number(score);
  if (!Number.isFinite(numeric)) {
    return 0;
  }
  return Math.max(0, Math.min(100, Math.round(numeric)));
}

export function getScoreRating(score) {
  const safeScore = clampScore(score);
  if (safeScore >= 95) return 'SSS';
  if (safeScore >= 90) return 'S';
  if (safeScore >= 80) return 'A';
  if (safeScore >= 70) return 'B';
  if (safeScore >= 60) return 'C';
  return 'D';
}
