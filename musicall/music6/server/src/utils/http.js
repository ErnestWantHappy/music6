export function ok(res, data = {}, message = 'ok', status = 200) {
  return res.status(status).json({
    success: true,
    message,
    data
  });
}

export function fail(res, message = '请求失败', status = 400, details = null) {
  return res.status(status).json({
    success: false,
    message,
    details
  });
}
