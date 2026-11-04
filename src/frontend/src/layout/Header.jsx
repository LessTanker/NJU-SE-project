import { LogOut, Plus, Settings2, UserRound, UsersRound } from 'lucide-react';
import React, { useEffect, useState } from 'react';
import { useApp } from '../app/context.js';
import { go } from '../app/router.js';
import { Avatar, Button } from '../components/common.jsx';

function WhaleMark() {
  return (
    <svg width="32" height="32" viewBox="0 0 44 40" fill="none" aria-hidden="true">
      <path
        d="M4 24c0-6.2 5-10 11.5-10 7 0 9.5 5 13 9.1 2.5-.7 4.1-2.2 4.8-4.8-2.5-.7-3.7-2.4-3.7-4.9 3 .1 5.2 1.4 6.4 3.8 1.3-2.2 3.1-3.3 5.5-3.3-.1 3.8-1.7 6.1-4.5 7.1C35.7 29.1 28.2 34 18.5 34 10.8 34 4 30.4 4 24Z"
        fill="currentColor"
      />
      <circle cx="11" cy="22" r="1.4" fill="white" />
      <path
        d="M6.5 27c3.5 3 8.2 4.3 13.4 3.7M21 24.5l-1 4.5 4-2"
        stroke="white"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M15 10V7m0 0c0-4-5-4-5-1m5 1c0-4 5-4 5-1"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function Header() {
  const { user, run, route, openDemo, state } = useApp();
  const admin = user?.role === 'admin';
  const [menuOpen, setMenuOpen] = useState(false);
  useEffect(() => setMenuOpen(false), [route]);
  return (
    <header className="site-header">
      <div className="header-inner">
        <a className="brand" href={admin ? '#/admin/review' : '#/market'}>
          <span className="brand-mark">
            <WhaleMark />
          </span>
          <span>
            南小闲<span className="brand-light brand-plus">plus</span>
          </span>
        </a>
        <nav className="top-nav" aria-label={admin ? '后台导航' : '主导航'}>
          {admin ? (
            <a className="active" href="#/admin/review">
              管理后台
            </a>
          ) : (
            [
              ['market', '逛一逛'],
              ['mine', '我的闲置'],
              ['reservations', '我的预约'],
              ['trades', '我的交易'],
            ].map(([path, label]) => (
              <a
                key={path}
                className={
                  route === path || (path === 'market' && route.startsWith('item/')) ? 'active' : ''
                }
                href={'#/' + path}
              >
                {label}
              </a>
            ))
          )}
        </nav>
        <div className="header-actions">
          {!admin && (
            <Button className="publish-trigger" onClick={() => go(user ? 'publish' : 'login')}>
              <Plus size={20} aria-hidden="true" />
              发布闲置
            </Button>
          )}
          <div className="account-menu">
            <button
              className="account-trigger"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen(!menuOpen)}
              aria-label="账号菜单"
            >
              <Avatar user={user} />
            </button>
            {menuOpen && (
              <div className="dropdown">
                <strong>{user?.name || '欢迎来到南小闲plus'}</strong>
                {user && !admin && (
                  <button onClick={() => go('profile')}>
                    <Settings2 size={15} />
                    个人资料
                  </button>
                )}
                {state.demo && (
                  <button
                    onClick={() => {
                      openDemo();
                      setMenuOpen(false);
                    }}
                  >
                    <UsersRound size={15} />
                    演示账号
                  </button>
                )}
                {user ? (
                  <button
                    onClick={async () => {
                      await run({ type: 'LOGOUT' }, '已退出登录');
                      setMenuOpen(false);
                      go('market');
                    }}
                  >
                    <LogOut size={15} />
                    退出登录
                  </button>
                ) : (
                  <button onClick={() => go('login')}>
                    <UserRound size={15} />
                    登录 / 注册
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
