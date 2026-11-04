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
  if (!response.ok) throw new Error(data?.detail || '服务暂不可用，请稍后查询最新结果。');
  return data;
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
  const itemId = encodeURIComponent(c.itemId || '');
  const reservationId = encodeURIComponent(c.reservationId || '');
  const userId = encodeURIComponent(c.userId || '');
  const version =
    c.version ?? c.fields?.version ?? state.items.find((item) => item.id === c.itemId)?.version;
  const post = (path, body = {}) => request(path, { method: 'POST', body });
  switch (c.type) {
    case 'LOGIN':
    case 'REGISTER':
      return post('/auth/' + c.type.toLowerCase(), { username: c.username, password: c.password });
    case 'LOGOUT':
      return post('/auth/logout');
    case 'PROFILE': {
      const { name, department, phone, wechat } = c;
      return request('/profile', { method: 'PATCH', body: { name, department, phone, wechat } });
    }
    case 'SAVE_ITEM': {
      const fields = Object.fromEntries(
        ['title', 'category', 'price', 'image', 'description', 'condition', 'location'].map(
          (key) => [key, c.fields[key] ?? ''],
        ),
      );
      return request('/items' + (c.itemId ? '/' + itemId : ''), {
        method: c.itemId ? 'PUT' : 'POST',
        body: { fields, submit: c.submit, version },
      });
    }
    case 'WITHDRAW':
    case 'OFFSHELF':
    case 'REVIEW':
    case 'VIOLATION':
      return post(`/items/${itemId}/${c.type.toLowerCase()}`, {
        version,
        reason: c.reason || '',
        approved: c.approved,
      });
    case 'RESERVE':
      return post('/reservations?itemId=' + itemId, { requestId: c.requestId, version });
    case 'ACCEPT':
    case 'REJECT':
    case 'CANCEL':
    case 'CONFIRM':
      return post(`/reservations/${reservationId}/${c.type.toLowerCase()}`, {
        reason: c.reason || '',
      });
    case 'DISABLE_USER':
      return post(`/admin/users/${userId}/disable`, { reason: c.reason || '' });
    case 'INSPECT':
      return post(`/admin/users/${userId}/inspect`, { reason: c.reason || '' });
    default:
      throw new Error('未知操作');
  }
}
