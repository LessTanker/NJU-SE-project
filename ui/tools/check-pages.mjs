import assert from 'node:assert/strict';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';
import { makeSeed } from '../src/domain.mjs';

const server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: 'custom' });
try {
  const { default: App } = await server.ssrLoadModule('/src/App.jsx');
  const cases = [
    ['market', 'u1', '搜索校园好物'],
    ['item/i1', 'u1', '申请预约'],
    ['mine', 'u1', '我的闲置'],
    ['publish', 'u1', '发布一件好物'],
    ['edit/i9', 'u1', '编辑闲置'],
    ['reservations', 'u1', '我发出的预约'],
    ['trades', 'u1', '已完成的交易'],
    ['profile', 'u1', '昵称'],
    ['login', null, '很高兴，再见到你'],
    ['register', null, '成为校园新朋友'],
    ['admin/review', 'admin', '等待你的审核'],
    ['admin/items', 'admin', '商品管理'],
    ['admin/users', 'admin', '校园用户'],
    ['admin/logs', 'admin', '操作日志'],
    ['admin/stats', 'admin', '各分类当前在售数量'],
    ['admin/review', 'u1', '这是管理员工作台'],
    ['mine', null, '很高兴，再见到你'],
    ['item/i10', 'u2', '商品暂不可公开查看'],
    ['missing', 'u1', '页面暂未找到'],
  ];
  for (const [route, sessionId, expected] of cases) {
    const data = makeSeed();
    data.sessionId = sessionId;
    globalThis.window = {
      location: { hash: '#/' + route },
      localStorage: { getItem: () => JSON.stringify(data) },
    };
    const html = renderToStaticMarkup(React.createElement(App));
    assert.ok(html.includes(expected), route + ' did not render its expected content');
    assert.ok(!html.includes('NaN'), route + ' contains an invalid number');
    console.log('PASS ' + route + ' [' + (sessionId || 'guest') + ']');
  }
  console.log(cases.length + ' page and route-guard checks passed.');
} finally {
  delete globalThis.window;
  await server.close();
}
