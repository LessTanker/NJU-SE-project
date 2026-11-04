import {
  CalendarDays,
  ChartNoAxesCombined,
  ClipboardCheck,
  Package,
  ReceiptText,
  ScrollText,
  UserRound,
  UsersRound,
} from 'lucide-react';
import React from 'react';
import { useApp } from '../app/context.js';
import { Avatar } from '../components/common.jsx';

const personalNav = [
  ['mine', '我的闲置', Package],
  ['reservations', '我的预约', CalendarDays],
  ['trades', '我的交易', ReceiptText],
  ['profile', '个人资料', UserRound],
];

const adminNav = [
  ['admin/review', '商品审核', ClipboardCheck],
  ['admin/items', '商品管理', Package],
  ['admin/users', '用户管理', UsersRound],
  ['admin/logs', '操作日志', ScrollText],
  ['admin/stats', '业务统计', ChartNoAxesCombined],
];

export function Workbench({ children, admin = false }) {
  const { user, route, state } = useApp();
  return (
    <div className={'workbench ' + (admin ? 'admin-workbench' : 'personal-workbench')}>
      <aside className="sidebar">
        {admin && <span className="sidebar-label">CAMPUS CONSOLE</span>}
        <div className="sidebar-person">
          <Avatar user={user} size="large" />
          <strong>{user?.name}</strong>
          {admin && <span>校园管理工作台</span>}
        </div>
        <nav aria-label={admin ? '管理导航' : '个人中心导航'}>
          {(admin ? adminNav : personalNav).map(([path, label, Icon]) => (
            <a
              key={path}
              className={route === path || route.startsWith(path + '/') ? 'active' : ''}
              href={'#/' + path}
            >
              <Icon size={18} />
              {label}
              {path === 'admin/review' && (
                <small>{state.items.filter((item) => item.status === '待审').length}</small>
              )}
            </a>
          ))}
        </nav>
      </aside>
      <section className="workspace-content">{children}</section>
    </div>
  );
}
