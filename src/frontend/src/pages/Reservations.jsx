import { Check, CheckCircle2, Clock3, Info, UserRound } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../app/context.js';
import { go } from '../app/router.js';
import { Avatar, Badge, Button, Empty, PageTitle } from '../components/common.jsx';
import { DAY, RESERVATION_STATES } from '../constants.js';
import { date, money } from '../utils/format.js';

export function Reservations() {
  const { state, user } = useApp();
  const [direction, setDirection] = useState('buy');
  const [status, setStatus] = useState('全部');
  const rows = state.reservations.filter(
    (row) =>
      (direction === 'buy' ? row.buyerId : row.sellerId) === user.id &&
      (status === '全部' || row.status === status),
  );
  return (
    <>
      <PageTitle title="我的预约" />
      <div className="panel-toolbar reservation-toolbar">
        <div className="segmented">
          <button
            className={direction === 'buy' ? 'active' : ''}
            onClick={() => setDirection('buy')}
          >
            我发出的预约
          </button>
          <button
            className={direction === 'sell' ? 'active' : ''}
            onClick={() => setDirection('sell')}
          >
            我收到的预约
            {state.reservations.some(
              (row) => row.sellerId === user.id && row.status === '待确认',
            ) && <i />}
          </button>
        </div>
        <select
          aria-label="筛选预约状态"
          value={status}
          onChange={(event) => setStatus(event.target.value)}
        >
          <option>全部</option>
          {RESERVATION_STATES.map((value) => (
            <option key={value}>{value}</option>
          ))}
        </select>
      </div>
      {rows.length ? (
        <div className="reservation-list">
          {rows.map((row) => (
            <ReservationCard key={row.id} reservation={row} />
          ))}
        </div>
      ) : (
        <Empty
          title="暂无相关预约"
          description="喜欢的好物，可以从一次预约开始。"
          action={
            <Button variant="secondary" onClick={() => go('market')}>
              去逛一逛
            </Button>
          }
        />
      )}
    </>
  );
}

function ReservationCard({ reservation: r }) {
  const { state, user, run, askReason } = useApp();
  const buyer = state.users.find((row) => row.id === r.buyerId);
  const seller = state.users.find((row) => row.id === r.sellerId);
  const isSeller = user.id === r.sellerId;
  const other = isSeller ? buyer : seller;
  const remaining = Math.max(0, Math.ceil((r.createdAt + DAY - Date.now()) / 60000));
  const confirmed = isSeller ? r.sellerConfirmedAt : r.buyerConfirmedAt;
  return (
    <article className="reservation-card">
      <div className="record-header">
        <span>
          预约编号 <b>{r.id}</b>
          <span className="record-date">{date(r.createdAt)}</span>
        </span>
        <Badge status={r.status} />
      </div>
      <div className="reservation-main">
        <a className="record-product" href={'#/item/' + r.itemId}>
          <img src={r.snapshot.image} alt="" />
          <div>
            <h3>{r.snapshot.title}</h3>
            <p>
              {r.snapshot.category} · {r.snapshot.condition}
            </p>
            <strong>
              ¥{money(r.price)}
              <span>预约时价格</span>
            </strong>
          </div>
        </a>
        <div className="reservation-person">
          <span>{isSeller ? '预约同学' : '卖家同学'}</span>
          <div>
            <Avatar user={other} />
            <strong>{other?.name}</strong>
          </div>
        </div>
      </div>
      <div className="progress-track">
        {[
          ['申请预约', true],
          ['卖家接受', !!r.acceptedAt],
          ['双方确认交接', r.status === '已完成'],
        ].map(([label, completed], index) => (
          <div className={completed ? 'complete' : ''} key={label}>
            <span>{completed ? <Check size={13} /> : index + 1}</span>
            {label}
          </div>
        ))}
      </div>
      {r.status === '待确认' && (
        <div className="reservation-notice">
          <Clock3 size={16} />
          {isSeller ? '请及时处理预约' : '等待卖家接受预约'}
          <strong>
            剩余 {Math.floor(remaining / 60)} 小时 {remaining % 60} 分钟
          </strong>
          <span>接受后，双方才可互看联系方式。</span>
        </div>
      )}
      {['已确认', '已完成'].includes(r.status) && (
        <div className="contact-panel">
          <div>
            <UserRound size={17} />
            <strong>对方联系方式</strong>
            <span>
              {other?.phone ? '手机：' + other.phone : ''}
              {other?.phone && other?.wechat ? ' · ' : ''}
              {other?.wechat ? '微信：' + other.wechat : ''}
            </span>
          </div>
          {r.status === '已确认' && <p>请自行约定线下交接时间，检查物品后分别确认交接。</p>}
        </div>
      )}
      {r.acceptedAt && (
        <div className="confirmation-row">
          <span className={r.buyerConfirmedAt ? 'confirmed' : ''}>
            <CheckCircle2 size={15} />
            买家{r.buyerConfirmedAt ? '已确认 · ' + date(r.buyerConfirmedAt) : '待确认交接'}
          </span>
          <span className={r.sellerConfirmedAt ? 'confirmed' : ''}>
            <CheckCircle2 size={15} />
            卖家{r.sellerConfirmedAt ? '已确认 · ' + date(r.sellerConfirmedAt) : '待确认交接'}
          </span>
        </div>
      )}
      {r.reason && (
        <p className="record-reason">
          <Info size={15} />
          {r.reason}
        </p>
      )}
      <div className="record-bottom">
        <span>
          {r.status === '已完成'
            ? '交接完成，感谢让好物继续发光。'
            : r.status === '已确认'
              ? '双方均确认后才会完成成交；单方确认后仍可取消。'
              : '仅记录线下交易，不涉及在线支付。'}
        </span>
        <div>
          {['待确认', '已确认'].includes(r.status) && (
            <button
              className="text-button muted"
              onClick={() =>
                askReason({
                  title: '取消本次预约',
                  optional: true,
                  command: { type: 'CANCEL', reservationId: r.id },
                  description: '无需对方同意；取消后正常商品将恢复在售，双方联系方式停止展示。',
                  confirm: '确认取消',
                  danger: true,
                })
              }
            >
              取消预约
            </button>
          )}
          {r.status === '待确认' && isSeller && (
            <>
              <Button
                variant="secondary"
                onClick={() =>
                  askReason({
                    title: '拒绝预约',
                    optional: true,
                    command: { type: 'REJECT', reservationId: r.id },
                    description: '拒绝后商品将恢复在售。',
                    confirm: '确认拒绝',
                  })
                }
              >
                拒绝
              </Button>
              <Button
                onClick={async () =>
                  await run(
                    { type: 'ACCEPT', reservationId: r.id },
                    '已接受预约，可以与对方约定线下交接',
                  )
                }
              >
                接受预约
              </Button>
            </>
          )}
          {r.status === '已确认' && (
            <Button
              disabled={!!confirmed}
              onClick={() =>
                askReason({
                  title: '确认已经线下交接',
                  optional: true,
                  command: { type: 'CONFIRM', reservationId: r.id },
                  description: '请确认你已检查并完成物品交接。双方均确认后，系统才会生成成交记录。',
                  confirm: '我已完成交接',
                  success: '交接确认已保存，请查看最新成交状态',
                })
              }
            >
              {confirmed ? '你已确认，等待对方' : '确认线下交接'}
            </Button>
          )}
          {r.status === '已完成' && (
            <Button variant="secondary" onClick={() => go('trades')}>
              查看成交记录
            </Button>
          )}
        </div>
      </div>
    </article>
  );
}
