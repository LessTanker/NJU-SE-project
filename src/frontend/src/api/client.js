// 会话由 HttpOnly Cookie 管理，浏览器不保存密码或业务数据。
export async function request(path, { method = 'GET', body, signal } = {}) {
  let response;
  try {
    response = await fetch('/api' + path, {
      method,
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'campus-web' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('连接中断，操作结果可能尚未确认；恢复连接后请先查询个人记录。');
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data?.ok === false)
    throw new Error(data?.error?.message || '服务暂不可用，请稍后查询最新结果。');
  return data?.data;
}

export function query(path, values) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) {
    if (value !== '' && value !== undefined && value !== null) params.set(key, value);
  }
  return path + '?' + params.toString();
}

export function execute(command, state) {
  const c = command;
  const version =
    c.version ?? c.fields?.version ?? state.items.find((item) => item.id === c.itemId)?.version;
  const post = (path, body = {}) => request(path, { method: 'POST', body });
  switch (c.type) {
    case 'LOGIN':
    case 'REGISTER':
      return post('/account', { action: c.type.toLowerCase(), username: c.username, password: c.password });
    case 'LOGOUT':
      return post('/account', { action: 'logout' });
    case 'PROFILE': {
      const { name, department, phone, wechat } = c;
      return post('/account', { action: 'updateProfile', name, department, phone, wechat });
    }
    case 'SAVE_ITEM': {
      const fields = Object.fromEntries(
        ['title', 'category', 'price', 'image', 'description', 'condition', 'location'].map(
          (key) => [key, c.fields[key] ?? ''],
        ),
      );
      return post('/items', { action: 'save', itemId: c.itemId || null, fields, submit: c.submit, version });
    }
    case 'WITHDRAW':
    case 'OFFSHELF':
      return post('/items', {
        action: c.type === 'WITHDRAW' ? 'withdraw' : 'takeOffShelf', itemId: c.itemId, version,
      });
    case 'REVIEW':
    case 'VIOLATION':
      return post('/admin', {
        action: c.type === 'REVIEW' ? 'review' : 'removeViolation', itemId: c.itemId, version,
        reason: c.reason || '',
        ...(c.type === 'REVIEW' ? { approved: c.approved } : {}),
      });
    case 'RESERVE':
      return post('/reservations', { action: 'create', itemId: c.itemId, requestId: c.requestId, version });
    case 'ACCEPT':
    case 'REJECT':
    case 'CANCEL':
    case 'CONFIRM':
      return post('/reservations', {
        action: c.type.toLowerCase(), reservationId: c.reservationId,
        ...(['REJECT', 'CANCEL'].includes(c.type) ? { reason: c.reason || '' } : {}),
      });
    case 'DISABLE_USER':
      return post('/admin', { action: 'disableUser', userId: c.userId, reason: c.reason || '' });
    case 'INSPECT':
      return post('/admin', { action: 'inspectUser', userId: c.userId, reason: c.reason || '' });
    default:
      throw new Error('未知操作');
  }
}
