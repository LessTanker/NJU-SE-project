import React from 'react';
import { PageTitle } from '../../components/common.jsx';
import { AdminItems } from './AdminItems.jsx';
import { AdminLogs } from './AdminLogs.jsx';
import { AdminReviews } from './AdminReviews.jsx';
import { AdminStats } from './AdminStats.jsx';
import { AdminUsers } from './AdminUsers.jsx';

export function AdminPage({ section }) {
  const titles = {
    review: ['商品审核', '认真把关，让校园里的每一次交换更放心。'],
    items: ['商品管理', '查看全部商品状态，及时处理违规信息。'],
    users: ['用户管理', '维护校园交易秩序，保护正常用户体验。'],
    logs: ['操作日志', '每一次关键操作，都留下清晰的记录。'],
    stats: ['业务统计', '看看校园里的好物，正在如何流转。'],
  };
  const [title, description] = titles[section] || titles.review;
  return (
    <>
      <PageTitle eyebrow="CAMPUS ADMINISTRATION" title={title} description={description} />
      {section === 'review' ? (
        <AdminReviews />
      ) : section === 'items' ? (
        <AdminItems />
      ) : section === 'users' ? (
        <AdminUsers />
      ) : section === 'logs' ? (
        <AdminLogs />
      ) : section === 'stats' ? (
        <AdminStats />
      ) : (
        <AdminReviews />
      )}
    </>
  );
}
