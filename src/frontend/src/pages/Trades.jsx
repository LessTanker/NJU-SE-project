import { CheckCircle2 } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../app/context.js';
import { Badge, Empty, PageTitle } from '../components/common.jsx';
import { date, money } from '../utils/format.js';

export function Trades() {
  const { state, user } = useApp();
  const [direction, setDirection] = useState('all');
  const rows = state.trades.filter(
    (row) =>
      (row.buyerId === user.id || row.sellerId === user.id) &&
      (direction === 'all' || (direction === 'buy' ? row.buyerId : row.sellerId) === user.id),
  );
  return (
    <>
      <PageTitle title="我的交易" />
      <div className="panel">
        <div className="panel-toolbar">
          <h2>
            已完成的交易 <small>{rows.length}</small>
          </h2>
          <select
            aria-label="交易方向"
            value={direction}
            onChange={(event) => setDirection(event.target.value)}
          >
            <option value="all">全部交易</option>
            <option value="buy">我买到的</option>
            <option value="sell">我卖出的</option>
          </select>
        </div>
        {rows.length ? (
          rows.map((row) => (
            <article className="trade-card" key={row.id}>
              <div className="record-header">
                <span>
                  成交编号 <b>{row.id}</b> · 原预约 {row.reservationId}
                </span>
                <Badge status="已完成" />
              </div>
              <div className="reservation-main">
                <a className="record-product" href={'#/item/' + row.itemId}>
                  <img src={row.snapshot.image} alt="" />
                  <div>
                    <h3>{row.snapshot.title}</h3>
                    <p>
                      {row.buyerId === user.id ? '我买到的' : '我卖出的'} · {date(row.completedAt)}{' '}
                      完成
                    </p>
                    <strong>
                      ¥{money(row.price)}
                      <span>成交历史价格</span>
                    </strong>
                  </div>
                </a>
                <div className="trade-confirmations">
                  <span>
                    <CheckCircle2 size={14} />
                    买家确认 {date(row.buyerConfirmedAt)}
                  </span>
                  <span>
                    <CheckCircle2 size={14} />
                    卖家确认 {date(row.sellerConfirmedAt)}
                  </span>
                </div>
              </div>
            </article>
          ))
        ) : (
          <Empty
            title="还没有已完成的交易"
            description="买卖双方均确认交接后，成交记录会出现在这里。"
          />
        )}
      </div>
    </>
  );
}
