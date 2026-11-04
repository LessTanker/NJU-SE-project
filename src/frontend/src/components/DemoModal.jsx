import React from 'react';
import { useApp } from '../app/context.js';
import { go } from '../app/router.js';
import { Modal } from './Modal.jsx';
const accounts = [
  ['lin', '林同学'],
  ['chen', '陈同学'],
  ['zhou', '周同学'],
  ['admin', '管理员'],
];
export function DemoModal({ onClose }) {
  const { run, busy } = useApp();
  return (
    <Modal title="演示账号" onClose={onClose}>
      <p>演示密码均为 demo123。切换账号可体验不同身份，已有商品和交易记录会保留。</p>
      <div className="demo-accounts">
        {accounts.map(([username, name]) => (
          <button
            disabled={busy}
            key={username}
            onClick={async () => {
              if (await run({ type: 'LOGIN', username, password: 'demo123' }, '已登录为' + name)) {
                onClose();
                go('market');
              }
            }}
          >
            <strong>{name}</strong>
            <span>{username}</span>
          </button>
        ))}
      </div>
    </Modal>
  );
}
