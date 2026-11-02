export const CATEGORIES = ['数码电子', '书籍教材', '生活好物', '运动户外', '服饰配件'];
export const ITEM_STATES = ['草稿', '待审', '审核驳回', '在售', '预约中', '已下架', '违规下架', '已售出'];
export const RESERVATION_STATES = ['待确认', '已确认', '已拒绝', '已取消', '已超时', '已完成'];
export const DEMO_PASSWORD_HASH = 'd3ad9315b7be5dd53b31a273b3b3aba5defe700808305aa16a3062b76658a791';
export const DAY = 24 * 60 * 60 * 1000;
const activeReservation = r => ['待确认', '已确认'].includes(r.status);
const id = prefix => prefix + '-' + crypto.randomUUID().slice(0, 8);
const fail = message => { throw new Error(message); };

export function makeSeed(now = Date.now()) {
  const users = [
    { id: 'u1', username: 'lin', name: '林同学', avatar: '林', department: '计算机学院', wechat: 'lin_campus', phone: '', role: 'user' },
    { id: 'u2', username: 'chen', name: '陈同学', avatar: '陈', department: '新闻传播学院', wechat: 'chen_studio', phone: '', role: 'user' },
    { id: 'u3', username: 'zhou', name: '周同学', avatar: '周', department: '文学院', wechat: '', phone: '13800000003', role: 'user' },
    { id: 'admin', username: 'admin', name: '校园管理员', avatar: '管', department: '校园服务中心', wechat: '', phone: '', role: 'admin' },
  ].map(user => ({ ...user, active: true, passwordHash: DEMO_PASSWORD_HASH, createdAt: now - DAY * 90 }));
  const definitions = [
    ['i1', '索尼 WH-1000XM4 降噪耳机', 580, '数码电子', 'headphones', 'u2', '在售', '通勤和自习的好搭子，降噪正常，附原装收纳包。耳罩已清洁，无维修记录。', '九成新'],
    ['i2', '《设计心理学》全套 4 册', 65, '书籍教材', 'books', 'u3', '在售', '读完了想把好书传下去。少量铅笔标注，书页干净，整套一起出。', '近全新'],
    ['i3', '复古小台灯 · 暖光可调', 35, '生活好物', 'lamp', 'u2', '在售', '宿舍桌面的小太阳，三档亮度，USB 供电。毕业整理闲置，功能正常。', '九成新'],
    ['i4', '迪卡侬城市通勤自行车', 260, '运动户外', 'bike', 'u3', '在售', '校园内骑行很方便，刚调过刹车，轮胎状态良好。可在图书馆门口看车。', '八成新'],
    ['i5', '罗技 K380 无线键盘', 85, '数码电子', 'keyboard', 'u2', '在售', '三设备切换，所有按键正常，适合平板和笔记本。附电池。', '九成新'],
    ['i6', '帆布双肩包 · 奶油白', 48, '服饰配件', 'bag', 'u3', '在售', '能装下 14 寸笔记本，已清洗。背带和拉链完整，日常上课很合适。', '近全新'],
    ['i7', '富士 X-A5 微单相机', 1280, '数码电子', 'camera', 'u2', '预约中', '入门摄影很友好，附套机镜头、电池、充电器。镜头无霉无划痕。', '九成新'],
    ['i8', 'Bialetti 八角摩卡壶', 88, '生活好物', 'coffee', 'u3', '在售', '两人份经典摩卡壶，密封圈完好。宿舍搬家整理，附使用说明。', '九成新'],
    ['i9', '高等数学上下册 · 同济版', 28, '书籍教材', 'books', 'u1', '在售', '课程结束转给有需要的同学，重点章节有笔记。', '八成新'],
    ['i10', '周末骑行头盔', 75, '运动户外', 'helmet', 'u1', '待审', '仅佩戴两次，没有磕碰，M 码，可调节头围。', '近全新'],
    ['i11', '宿舍收纳边桌', 40, '生活好物', 'table', 'u1', '草稿', '整理宿舍时多出来的小边桌。', '九成新'],
    ['i12', '轻便校园通勤自行车', 180, '运动户外', 'bike', 'u1', '预约中', '适合校园短途骑行，刹车和车铃均正常。', '八成新'],
    ['i13', '戴尔 24 寸显示器', 380, '数码电子', 'monitor', 'u1', '已售出', '1080P 屏幕，带底座和电源线，无坏点。', '九成新'],
    ['i14', '几乎全新帆布包', 32, '服饰配件', 'bag', 'u2', '待审', '轻便耐装，适合日常上课使用。', '近全新'],
    ['i15', '台灯（待补充说明）', 30, '生活好物', 'lamp', 'u1', '审核驳回', '暖光台灯，正常使用。', '九成新'],
    ['i16', '旧款机械键盘', 90, '数码电子', 'keyboard', 'u1', '已下架', '换了新键盘，旧键盘所有按键正常。', '八成新'],
  ];
  const items = definitions.map((row, index) => {
    const [itemId, title, price, category, art, sellerId, status, description, condition] = row;
    return { id: itemId, title, price, category, image: '/images/' + art + '.svg', sellerId, status, description, condition,
      location: index % 2 ? '图书馆附近' : '学生生活区', createdAt: now - (index + 1) * 2 * 3600000,
      publishedAt: now - (index + 1) * 2 * 3600000, reason: itemId === 'i15' ? '请补充台灯的接口及供电方式，便于同学了解。' : '' };
  });
  const snapshot = itemId => structuredClone(items.find(item => item.id === itemId));
  const reservations = [
    { id: 'R-1001', itemId: 'i7', buyerId: 'u1', sellerId: 'u2', price: 1280, status: '已确认', createdAt: now - DAY / 2, acceptedAt: now - DAY / 3, buyerConfirmedAt: null, sellerConfirmedAt: now - 3600000, snapshot: snapshot('i7') },
    { id: 'R-1002', itemId: 'i12', buyerId: 'u3', sellerId: 'u1', price: 180, status: '待确认', createdAt: now - DAY / 4, buyerConfirmedAt: null, sellerConfirmedAt: null, snapshot: snapshot('i12') },
    { id: 'R-1003', itemId: 'i13', buyerId: 'u3', sellerId: 'u1', price: 380, status: '已完成', createdAt: now - DAY * 4, acceptedAt: now - DAY * 4 + 3600000, buyerConfirmedAt: now - DAY * 3, sellerConfirmedAt: now - DAY * 3 + 60000, completedAt: now - DAY * 3 + 60000, snapshot: snapshot('i13') },
  ];
  return { version: 1, users, items, reservations, sessionId: 'u1',
    trades: [{ id: 'T-1001', reservationId: 'R-1003', itemId: 'i13', buyerId: 'u3', sellerId: 'u1', price: 380, buyerConfirmedAt: reservations[2].buyerConfirmedAt, sellerConfirmedAt: reservations[2].sellerConfirmedAt, completedAt: reservations[2].completedAt, snapshot: snapshot('i13') }],
    logs: [
      { id: 'L-1001', actorId: 'u3', at: now - DAY * 3 + 60000, type: '成交', targetId: 'i13', detail: '双方确认线下交接，成交金额 ¥380.00', result: '成功' },
      { id: 'L-1002', actorId: 'u1', at: now - DAY / 4, type: '预约', targetId: 'i12', detail: '商品已被预约，等待卖家确认', result: '成功' },
      { id: 'L-1003', actorId: 'admin', at: now - DAY, type: '审核驳回', targetId: 'i15', detail: items.find(item => item.id === 'i15').reason, result: '成功' },
    ] };
}

export function currentUser(state) { return state.users.find(user => user.id === state.sessionId && user.active); }
export function canSeeItem(state, itemId) {
  const item = state.items.find(row => row.id === itemId);
  const user = currentUser(state);
  return !!item && (item.status === '在售' || user?.role === 'admin' || item.sellerId === user?.id ||
    state.reservations.some(r => r.itemId === item.id && r.buyerId === user?.id));
}
export function canSeeContact(reservation) { return ['已确认', '已完成'].includes(reservation.status); }
export async function hashPassword(password) {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(password));
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
}
export function validateFields(fields) {
  if (!fields.title?.trim()) fail('请填写商品标题');
  if (!CATEGORIES.includes(fields.category)) fail('请选择商品分类');
  if (!fields.image || !(/^\/images\/[\w-]+\.svg$/.test(fields.image) || /^data:image\/(png|jpeg|webp);base64,/.test(fields.image))) fail('请上传 PNG、JPG 或 WebP 商品图片');
  const price = String(fields.price).trim();
  if (!/^(0|[1-9]\d{0,4})(\.\d{1,2})?$/.test(price) || +price < 0.01 || +price > 99999.99) fail('价格须为 0.01—99999.99 元，最多两位小数');
}
function log(state, actorId, type, targetId, detail, now, result = '成功') {
  state.logs.unshift({ id: id('L'), actorId, type, targetId, detail, at: now, result });
}
function release(state, reservation) {
  const item = state.items.find(row => row.id === reservation.itemId);
  if (item?.status === '预约中') item.status = '在售';
}
function expire(state, now) {
  for (const reservation of state.reservations) {
    if (reservation.status === '待确认' && now - reservation.createdAt >= DAY) {
      reservation.status = '已超时';
      reservation.reason = '卖家在 24 小时内未接受预约';
      reservation.endedAt = now;
      release(state, reservation);
      log(state, 'system', '超时', reservation.id, reservation.reason, now);
    }
  }
}

// A command either succeeds as a whole or throws without changing the original state.
// This is a browser-local demo model, not a substitute for server-side authorization.
export function applyCommand(original, command, now = Date.now()) {
  const state = structuredClone(original);
  expire(state, now);
  const user = currentUser(state);
  const requireUser = () => user || fail('请先登录后再操作');
  const requireAdmin = () => { if (requireUser().role !== 'admin') fail('该操作仅限管理员'); };
  const requireRegular = () => { if (requireUser().role !== 'user') fail('请使用普通用户账号办理交易'); };
  const itemById = itemId => state.items.find(row => row.id === itemId) || fail('商品不存在');
  const reasonRequired = () => command.reason?.trim() || fail('请填写处理原因');
  if (command.type === 'TICK') return state;
  if (command.type === 'LOGIN') {
    const account = state.users.find(row => row.username === command.username.trim());
    if (!account || account.passwordHash !== command.passwordHash) fail('用户名或密码错误');
    if (!account.active) fail('账号已停用，请联系管理员');
    state.sessionId = account.id;
    return state;
  }
  if (command.type === 'LOGOUT') { state.sessionId = null; return state; }
  if (command.type === 'REGISTER') {
    const username = command.username.trim();
    if (!/^[a-zA-Z0-9_\u4e00-\u9fff]{2,20}$/.test(username)) fail('用户名需为 2—20 位汉字、字母、数字或下划线');
    if (state.users.some(row => row.username === username)) fail('这个用户名已被使用');
    if (!/^[a-f0-9]{64}$/.test(command.passwordHash)) fail('请填写有效密码');
    const account = { id: id('U'), username, name: username, avatar: username[0], role: 'user', active: true,
      department: '校园新朋友', phone: '', wechat: '', passwordHash: command.passwordHash, createdAt: now };
    state.users.push(account);
    state.sessionId = account.id;
    return state;
  }
  requireUser();
  if (command.type === 'PROFILE') {
    user.name = command.name?.trim() || user.name;
    user.phone = command.phone?.trim() || '';
    user.wechat = command.wechat?.trim() || '';
    user.department = command.department?.trim() || '';
    user.avatar = user.name[0];
  } else if (command.type === 'SAVE_ITEM') {
    requireRegular();
    const existing = command.itemId ? itemById(command.itemId) : null;
    if (existing && existing.sellerId !== user.id) fail('只能编辑自己的商品');
    if (existing && !['草稿', '审核驳回', '已下架', '在售'].includes(existing.status)) fail('商品状态已变化，当前不可编辑');
    if (existing && ['在售', '已下架'].includes(existing.status) && !command.submit) fail('修改该商品后须提交审核');
    const source = command.fields || {};
    const fields = Object.fromEntries(['title', 'category', 'price', 'image', 'description', 'condition', 'location'].map(key => [key, source[key] ?? '']));
    if (command.submit) validateFields(fields);
    const item = existing || { id: id('I'), sellerId: user.id, createdAt: now, publishedAt: null };
    Object.assign(item, fields, { title: fields.title.trim(), price: Number(fields.price) || 0, reason: '' });
    item.status = command.submit ? '待审' : (existing?.status === '审核驳回' ? '审核驳回' : '草稿');
    if (!existing) state.items.unshift(item);
    log(state, user.id, command.submit ? '提交审核' : '保存草稿', item.id, item.title || '未命名草稿', now);
  } else if (command.type === 'WITHDRAW' || command.type === 'OFFSHELF') {
    const item = itemById(command.itemId);
    if (item.sellerId !== user.id) fail('只能操作自己的商品');
    if (command.type === 'WITHDRAW' && item.status !== '待审') fail('审核已结束，无法撤回');
    if (command.type === 'OFFSHELF' && item.status !== '在售') fail('只有无有效预约的在售商品可以下架');
    item.status = command.type === 'WITHDRAW' ? '草稿' : '已下架';
    log(state, user.id, command.type === 'WITHDRAW' ? '撤回审核' : '下架', item.id, item.title, now);
  } else if (command.type === 'REVIEW') {
    requireAdmin();
    const item = itemById(command.itemId);
    if (item.status !== '待审') fail('商品已不在待审状态，请刷新列表');
    if (command.approved) {
      item.status = '在售';
      item.publishedAt = now;
      item.reason = '';
    } else {
      item.reason = reasonRequired();
      item.status = '审核驳回';
    }
    log(state, user.id, command.approved ? '审核通过' : '审核驳回', item.id, item.reason || item.title, now);
  } else if (command.type === 'RESERVE') {
    requireRegular();
    const item = itemById(command.itemId);
    if (item.sellerId === user.id) fail('不能预约自己的商品');
    const existing = state.reservations.find(row => row.requestId === command.requestId && row.buyerId === user.id);
    if (existing && command.requestId) return state;
    if (item.status !== '在售' || state.reservations.some(row => row.itemId === item.id && activeReservation(row))) fail('商品已被预约或不再在售');
    const seller = state.users.find(row => row.id === item.sellerId);
    if (!seller?.active) fail('卖家账号不可用');
    if ((!user.phone && !user.wechat) || (!seller.phone && !seller.wechat)) fail('预约前，买卖双方均须填写手机或微信号');
    state.reservations.unshift({ id: id('R'), requestId: command.requestId, itemId: item.id, sellerId: item.sellerId, buyerId: user.id,
      price: item.price, status: '待确认', createdAt: now, buyerConfirmedAt: null, sellerConfirmedAt: null, snapshot: structuredClone(item) });
    item.status = '预约中';
    log(state, user.id, '预约', item.id, '申请成功，商品已占用，等待卖家确认', now);
  } else if (['ACCEPT', 'REJECT', 'CANCEL', 'CONFIRM'].includes(command.type)) {
    requireRegular();
    const reservation = state.reservations.find(row => row.id === command.reservationId) || fail('预约不存在');
    const isBuyer = reservation.buyerId === user.id;
    const isSeller = reservation.sellerId === user.id;
    if (!isBuyer && !isSeller) fail('只能操作本人参与的预约');
    const item = itemById(reservation.itemId);
    if (command.type === 'CONFIRM' && reservation.status === '已完成') return state;
    if (!activeReservation(reservation)) fail('预约已结束，请查看最新状态');
    if (command.type === 'ACCEPT' || command.type === 'REJECT') {
      if (!isSeller || reservation.status !== '待确认') fail('仅卖家可以处理待确认预约');
      if (now - reservation.createdAt >= DAY) fail('预约已超时');
      reservation.status = command.type === 'ACCEPT' ? '已确认' : '已拒绝';
      if (command.type === 'ACCEPT') reservation.acceptedAt = now;
      else { reservation.reason = command.reason?.trim() || '卖家拒绝了本次预约'; reservation.endedAt = now; release(state, reservation); }
    } else if (command.type === 'CANCEL') {
      reservation.status = '已取消';
      reservation.reason = command.reason?.trim() || '参与者取消预约';
      reservation.endedAt = now;
      release(state, reservation);
    } else {
      if (reservation.status !== '已确认') fail('须由卖家接受预约后才能确认交接');
      const field = isBuyer ? 'buyerConfirmedAt' : 'sellerConfirmedAt';
      if (reservation[field]) return state;
      reservation[field] = now;
      if (reservation.buyerConfirmedAt && reservation.sellerConfirmedAt) {
        reservation.status = '已完成';
        reservation.completedAt = now;
        item.status = '已售出';
        state.trades.unshift({ id: id('T'), reservationId: reservation.id, itemId: item.id, buyerId: reservation.buyerId, sellerId: reservation.sellerId,
          price: reservation.price, completedAt: now, buyerConfirmedAt: reservation.buyerConfirmedAt, sellerConfirmedAt: reservation.sellerConfirmedAt, snapshot: structuredClone(reservation.snapshot) });
      }
    }
    const types = { ACCEPT: '接受预约', REJECT: '拒绝', CANCEL: '取消', CONFIRM: reservation.status === '已完成' ? '成交' : '确认交接' };
    log(state, user.id, types[command.type], reservation.id, reservation.reason || item.title, now);
  } else if (command.type === 'VIOLATION') {
    requireAdmin();
    const item = itemById(command.itemId);
    if (['违规下架', '已售出'].includes(item.status)) fail('终止状态商品不可再次操作');
    item.reason = reasonRequired();
    item.status = '违规下架';
    for (const reservation of state.reservations.filter(row => row.itemId === item.id && activeReservation(row))) {
      reservation.status = '已取消'; reservation.reason = '商品违规下架：' + item.reason; reservation.endedAt = now;
    }
    log(state, user.id, '违规下架', item.id, item.reason, now);
  } else if (command.type === 'DISABLE_USER') {
    requireAdmin();
    const target = state.users.find(row => row.id === command.userId) || fail('用户不存在');
    if (target.role === 'admin' || !target.active) fail('该账号无法停用');
    const reason = reasonRequired();
    target.active = false;
    target.reason = reason;
    for (const item of state.items.filter(row => row.sellerId === target.id && ['在售', '预约中'].includes(row.status))) item.status = '已下架';
    for (const reservation of state.reservations.filter(row => activeReservation(row) && (row.buyerId === target.id || row.sellerId === target.id))) {
      reservation.status = '已取消'; reservation.reason = '关联账号已停用：' + reason; reservation.endedAt = now;
      release(state, reservation);
    }
    log(state, user.id, '账号停用', target.id, reason, now);
  } else if (command.type === 'INSPECT') {
    requireAdmin();
    const target = state.users.find(row => row.id === command.userId);
    if (!target) fail('用户不存在');
    log(state, user.id, '管理员核查', target.id, reasonRequired(), now);
  } else fail('不支持的操作');
  return state;
}

export function readState(storage) {
  try {
    const saved = JSON.parse(storage.getItem('shiguang-campus-v1'));
    if (saved?.version === 1 && ['users', 'items', 'reservations', 'trades', 'logs'].every(key => Array.isArray(saved[key]))) return applyCommand(saved, { type: 'TICK' });
  } catch { /* Broken or unavailable local storage falls back to the demo dataset. */ }
  return makeSeed();
}

export function recordFailure(original, command, message, now = Date.now()) {
  const state = structuredClone(original);
  // Log only the command category, target and result, never form fields or credentials.
  const targetId = command.itemId || command.reservationId || command.userId || 'session';
  log(state, currentUser(state)?.id || 'guest', '操作失败', targetId, command.type + '：' + message, now, '失败');
  return state;
}
