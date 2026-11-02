import test from 'node:test';
import assert from 'node:assert/strict';
import { makeSeed, applyCommand, DAY, canSeeContact, canSeeItem, hashPassword, DEMO_PASSWORD_HASH, validateFields, readState, recordFailure } from './domain.mjs';

const NOW = Date.parse('2026-11-01T12:00:00+08:00');
const seed = () => makeSeed(NOW);
const login = (state, username) => applyCommand(state, { type: 'LOGIN', username, passwordHash: DEMO_PASSWORD_HASH }, NOW);
const command = (state, value, now = NOW) => applyCommand(state, value, now);
const item = (state, id) => state.items.find(row => row.id === id);
const reservation = (state, id) => state.reservations.find(row => row.id === id);

test('demo password hash matches browser SHA-256 implementation', async () => {
  assert.equal(await hashPassword('demo123'), DEMO_PASSWORD_HASH);
});
test('register always creates an ordinary account and rejects duplicate usernames', () => {
  let state = command(seed(), { type: 'REGISTER', username: 'newstudent', passwordHash: DEMO_PASSWORD_HASH, role: 'admin' });
  assert.equal(state.users.at(-1).role, 'user');
  assert.throws(() => command(state, { type: 'REGISTER', username: 'lin', passwordHash: DEMO_PASSWORD_HASH }), /已被使用/);
});
test('a successful reservation immediately occupies the item and preserves its price', () => {
  const original = seed();
  let state = command(original, { type: 'RESERVE', itemId: 'i1', requestId: 'retry-1' });
  assert.equal(item(state, 'i1').status, '预约中');
  const created = state.reservations[0];
  assert.equal(created.status, '待确认');
  assert.equal(created.price, 580);
  assert.equal(created.snapshot.title, item(state, 'i1').title);
  assert.equal(item(original, 'i1').status, '在售');
  assert.equal(canSeeContact(created), false);
  const retry = command(state, { type: 'RESERVE', itemId: 'i1', requestId: 'retry-1' });
  assert.equal(retry.reservations.length, state.reservations.length);
  const other = login(state, 'zhou');
  assert.throws(() => command(other, { type: 'RESERVE', itemId: 'i1', requestId: 'second-buyer' }), /不再在售/);
});
test('self-reservation, missing contacts and non-public items are rejected atomically', () => {
  const original = seed();
  assert.throws(() => command(original, { type: 'RESERVE', itemId: 'i9' }), /自己/);
  const state = structuredClone(original); state.users[0].phone = ''; state.users[0].wechat = '';
  assert.throws(() => command(state, { type: 'RESERVE', itemId: 'i1' }), /联系方式|手机或微信/);
  assert.equal(canSeeItem(original, 'i10'), true);
  assert.equal(canSeeItem(login(original, 'zhou'), 'i10'), false);
  assert.equal(canSeeItem(command(original, { type: 'LOGOUT' }), 'i7'), false);
  assert.equal(canSeeItem(original, 'i7'), true);
});
test('only the seller can accept, and only after acceptance can contacts be exchanged', () => {
  let state = command(seed(), { type: 'RESERVE', itemId: 'i1', requestId: 'r' });
  const recordId = state.reservations[0].id;
  assert.throws(() => command(state, { type: 'ACCEPT', reservationId: recordId }), /仅卖家/);
  assert.throws(() => command(state, { type: 'CONFIRM', reservationId: recordId }), /接受/);
  state = login(state, 'chen');
  state = command(state, { type: 'ACCEPT', reservationId: recordId });
  assert.equal(canSeeContact(reservation(state, recordId)), true);
  assert.equal(item(state, 'i1').status, '预约中');
});
test('24 hours is an exclusive acceptance deadline; an expired pending reservation releases its item', () => {
  let state = command(seed(), { type: 'RESERVE', itemId: 'i1', requestId: 'r' });
  const recordId = state.reservations[0].id;
  state = login(state, 'chen');
  assert.equal(reservation(command(state, { type: 'ACCEPT', reservationId: recordId }, NOW + DAY - 1), recordId).status, '已确认');
  assert.throws(() => command(state, { type: 'ACCEPT', reservationId: recordId }, NOW + DAY), /结束|超时/);
  state = command(state, { type: 'TICK' }, NOW + DAY);
  assert.equal(reservation(state, recordId).status, '已超时');
  assert.equal(item(state, 'i1').status, '在售');
  assert.equal(state.logs[0].actorId, 'system');
});
test('accepted reservations have no automatic transaction timeout', () => {
  const state = command(seed(), { type: 'TICK' }, NOW + DAY * 60);
  assert.equal(reservation(state, 'R-1001').status, '已确认');
});
test('one confirmation does not complete a trade; two confirmations create exactly one record', () => {
  let state = command(seed(), { type: 'CONFIRM', reservationId: 'R-1001' });
  assert.equal(reservation(state, 'R-1001').status, '已完成');
  assert.equal(item(state, 'i7').status, '已售出');
  const trade = state.trades.find(row => row.reservationId === 'R-1001');
  assert.equal(trade.price, 1280);
  const count = state.trades.length;
  state = command(state, { type: 'CONFIRM', reservationId: 'R-1001' });
  assert.equal(state.trades.length, count);
  assert.throws(() => command(state, { type: 'CANCEL', reservationId: 'R-1001' }), /已结束/);
});
test('the first confirmation alone keeps the reservation active and cancellable', () => {
  let state = command(seed(), { type: 'ACCEPT', reservationId: 'R-1002' });
  state = command(state, { type: 'CONFIRM', reservationId: 'R-1002' });
  assert.equal(reservation(state, 'R-1002').status, '已确认');
  assert.equal(item(state, 'i12').status, '预约中');
  assert.equal(state.trades.length, 1);
  state = login(state, 'zhou');
  state = command(state, { type: 'CONFIRM', reservationId: 'R-1002' });
  assert.equal(reservation(state, 'R-1002').status, '已完成');
  assert.equal(state.trades.length, 2);
});
test('a participant may cancel even after the other party has confirmed', () => {
  const state = command(seed(), { type: 'CANCEL', reservationId: 'R-1001', reason: '时间不合适' });
  assert.equal(reservation(state, 'R-1001').status, '已取消');
  assert.ok(reservation(state, 'R-1001').sellerConfirmedAt);
  assert.equal(canSeeContact(reservation(state, 'R-1001')), false);
  assert.equal(item(state, 'i7').status, '在售');
  assert.equal(state.trades.length, 1);
});
test('rejecting a pending reservation releases the item without creating a trade', () => {
  const state = command(seed(), { type: 'REJECT', reservationId: 'R-1002' });
  assert.equal(reservation(state, 'R-1002').status, '已拒绝');
  assert.equal(item(state, 'i12').status, '在售');
  assert.equal(state.trades.length, 1);
});
test('price boundaries and mandatory publication fields are enforced', () => {
  const fields = { title: '书', category: '书籍教材', image: '/images/books.svg', price: '0.01' };
  assert.doesNotThrow(() => validateFields(fields));
  assert.doesNotThrow(() => validateFields({ ...fields, price: '99999.99' }));
  for (const price of ['0', '-1', '100000', '2.555', 'NaN', '1e2']) assert.throws(() => validateFields({ ...fields, price }));
  assert.throws(() => validateFields({ ...fields, title: '' }), /标题/);
  assert.throws(() => validateFields({ ...fields, image: '' }), /图片/);
  assert.throws(() => validateFields({ ...fields, image: 'javascript:alert(1)' }), /图片/);
});
test('draft can be incomplete; a sale edit must re-enter review and remain private', () => {
  let state = command(seed(), { type: 'SAVE_ITEM', fields: {}, submit: false });
  assert.equal(state.items[0].status, '草稿');
  const fields = { ...item(state, 'i9'), price: '29.90' };
  assert.throws(() => command(state, { type: 'SAVE_ITEM', itemId: 'i9', fields, submit: false }), /须提交/);
  state = command(state, { type: 'SAVE_ITEM', itemId: 'i9', fields, submit: true });
  assert.equal(item(state, 'i9').status, '待审');
  assert.equal(canSeeItem(login(state, 'chen'), 'i9'), false);
  assert.throws(() => command(state, { type: 'SAVE_ITEM', itemId: 'i9', fields, submit: true }), /不可编辑/);
});
test('normal users cannot review; authorized review publishes and stale second reviews are rejected', () => {
  const original = seed();
  assert.throws(() => command(original, { type: 'REVIEW', itemId: 'i10', approved: true }), /管理员/);
  let state = command(login(original, 'admin'), { type: 'REVIEW', itemId: 'i10', approved: true });
  assert.equal(item(state, 'i10').status, '在售');
  assert.throws(() => command(state, { type: 'REVIEW', itemId: 'i10', approved: false, reason: '迟到的审核' }), /不在待审/);
});
test('violation removes the item, cancels active reservations and cannot be reversed', () => {
  let state = command(login(seed(), 'admin'), { type: 'VIOLATION', itemId: 'i7', reason: '信息存在违规' });
  assert.equal(item(state, 'i7').status, '违规下架');
  assert.equal(reservation(state, 'R-1001').status, '已取消');
  assert.throws(() => command(state, { type: 'VIOLATION', itemId: 'i7', reason: '重复' }), /终止状态/);
  state = login(state, 'chen');
  assert.throws(() => command(state, { type: 'SAVE_ITEM', itemId: 'i7', fields: item(state, 'i7'), submit: true }), /不可编辑/);
});
test('disabling the seller cancels reservations but does not return their goods to sale', () => {
  const state = command(login(seed(), 'admin'), { type: 'DISABLE_USER', userId: 'u2', reason: '违规核查' });
  assert.equal(item(state, 'i1').status, '已下架');
  assert.equal(item(state, 'i7').status, '已下架');
  assert.equal(reservation(state, 'R-1001').status, '已取消');
  assert.throws(() => login(state, 'chen'), /停用/);
});
test('disabling a buyer releases normal items and preserves completed history', () => {
  const state = command(login(seed(), 'admin'), { type: 'DISABLE_USER', userId: 'u3', reason: '违规核查' });
  assert.equal(item(state, 'i12').status, '在售');
  assert.equal(reservation(state, 'R-1002').status, '已取消');
  assert.equal(item(state, 'i13').status, '已售出');
  assert.equal(state.trades.length, 1);
});
test('administrator cannot confirm on behalf of either participant; inspection requires a reason', () => {
  const state = login(seed(), 'admin');
  assert.throws(() => command(state, { type: 'CONFIRM', reservationId: 'R-1001' }), /普通用户/);
  assert.throws(() => command(state, { type: 'INSPECT', userId: 'u1', reason: '' }), /原因/);
  assert.equal(command(state, { type: 'INSPECT', userId: 'u1', reason: '核查违规线索' }).logs[0].type, '管理员核查');
});
test('later item changes do not rewrite reservation or completed trade snapshots', () => {
  let state = command(seed(), { type: 'CANCEL', reservationId: 'R-1001' });
  state = login(state, 'chen');
  state = command(state, { type: 'SAVE_ITEM', itemId: 'i7', fields: { ...item(state, 'i7'), price: '1400', title: '修改后的相机' }, submit: true });
  assert.equal(reservation(state, 'R-1001').price, 1280);
  assert.equal(reservation(state, 'R-1001').snapshot.title, '富士 X-A5 微单相机');
});
test('broken local persistence falls back to a usable initial demo', () => {
  assert.equal(readState({ getItem: () => '{broken' }).items.length, 16);
  const saved = seed();
  assert.equal(readState({ getItem: () => JSON.stringify(saved) }).version, 1);
});
test('failed operations can be audited without exposing submitted credentials', () => {
  const original = seed();
  const state = recordFailure(original, { type: 'LOGIN', username: 'lin', password: 'secret-entered-password', passwordHash: 'private-hash' }, '用户名或密码错误', NOW);
  const entry = state.logs[0];
  assert.equal(entry.result, '失败');
  assert.equal(entry.type, '操作失败');
  assert.equal(entry.targetId, 'session');
  assert.doesNotMatch(JSON.stringify(entry), /secret-entered-password|private-hash/);
  assert.equal(original.logs.length, 3);
});
