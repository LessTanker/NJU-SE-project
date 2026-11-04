import { CheckCircle2, Clock3, Package, Plus, Recycle as Recycling } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../app/context.js';
import { go } from '../app/router.js';
import { Badge, Button, Empty, PageTitle, Summary } from '../components/common.jsx';
import { ITEM_STATES } from '../constants.js';
import { date, money } from '../utils/format.js';

export function MyItems() {
  const { state, user, run } = useApp();
  const [status, setStatus] = useState('全部');
  const ownItems = state.items
    .filter((item) => item.sellerId === user.id)
    .sort((a, b) => b.createdAt - a.createdAt);
  const items = ownItems.filter((item) => status === '全部' || item.status === status);
  return (
    <>
      <PageTitle
        title="我的闲置"
        action={
          <Button onClick={() => go('publish')}>
            <Plus size={16} />
            发布闲置
          </Button>
        }
      />
      <div className="summary-cards">
        <Summary label="全部闲置" value={ownItems.length} Icon={Package} />
        <Summary
          label="正在流转"
          value={ownItems.filter((item) => item.status === '在售').length}
          Icon={Recycling}
        />
        <Summary
          label="等待审核"
          value={ownItems.filter((item) => item.status === '待审').length}
          Icon={Clock3}
        />
        <Summary
          label="已经售出"
          value={ownItems.filter((item) => item.status === '已售出').length}
          Icon={CheckCircle2}
        />
      </div>
      <div className="panel">
        <div className="panel-toolbar">
          <h2>
            商品记录 <small>{items.length}</small>
          </h2>
          <select
            aria-label="筛选我的商品状态"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option>全部</option>
            {ITEM_STATES.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </div>
        {items.length ? (
          <div className="item-list">
            {items.map((item) => (
              <div className="management-item" key={item.id}>
                <img src={item.image || '/images/placeholder.svg'} alt="" />
                <div className="management-info">
                  <strong>{item.title || '未命名草稿'}</strong>
                  <span>
                    {item.category || '尚未分类'} · {date(item.createdAt)}
                  </span>
                  {item.reason && <p className="reason-text">{item.reason}</p>}
                </div>
                <strong className="table-price">¥{money(item.price)}</strong>
                <Badge status={item.status} />
                <div className="row-actions">
                  {['草稿', '审核驳回', '已下架', '在售'].includes(item.status) && (
                    <Button variant="secondary" onClick={() => go('edit/' + item.id)}>
                      {['在售', '已下架'].includes(item.status) ? '编辑并重审' : '编辑'}
                    </Button>
                  )}
                  {item.status === '待审' && (
                    <Button
                      variant="secondary"
                      onClick={async () =>
                        await run({ type: 'WITHDRAW', itemId: item.id }, '已撤回为草稿')
                      }
                    >
                      撤回审核
                    </Button>
                  )}
                  {item.status === '在售' && (
                    <button
                      className="text-button"
                      onClick={async () =>
                        await run({ type: 'OFFSHELF', itemId: item.id }, '商品已下架')
                      }
                    >
                      下架
                    </button>
                  )}
                  {item.status === '预约中' && (
                    <Button variant="secondary" onClick={() => go('reservations')}>
                      处理预约
                    </Button>
                  )}
                  {item.status === '已售出' && (
                    <button className="text-button" onClick={() => go('trades')}>
                      成交记录
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <Empty title="暂无该状态的商品" />
        )}
      </div>
    </>
  );
}
