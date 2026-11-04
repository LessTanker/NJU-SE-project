import { useResource } from '../api/useResource.js';
import { ArrowRight, Info, MapPin, ShieldCheck } from 'lucide-react';
import React, { useRef } from 'react';
import { useApp } from '../app/context.js';
import { go } from '../app/router.js';
import { Avatar, Badge, Button, Empty } from '../components/common.jsx';
import { date } from '../utils/format.js';

export function ItemDetail({ itemId }) {
  const { state, user, run } = useApp();
  const admin = user?.role === 'admin';
  const { data, error } = useResource('/items/' + encodeURIComponent(itemId));
  const item = data?.item;
  const requestId = useRef(crypto.randomUUID());
  if (!item)
    return (
      <Empty
        title={admin ? '商品详情暂不可查看' : '商品暂不可公开查看'}
        description={error || '正在读取商品…'}
        action={
          <Button onClick={() => go(admin ? 'admin/items' : 'market')}>
            {admin ? '返回商品管理' : '继续逛逛'}
          </Button>
        }
      />
    );
  const seller = data.seller;
  const own = user?.id === item.sellerId;
  const reservation = state.reservations.find(
    (row) => row.itemId === item.id && row.buyerId === user?.id,
  );
  return (
    <div className="detail-page">
      {admin && (
        <Button variant="secondary" onClick={() => go('admin/items')}>
          返回商品管理
        </Button>
      )}
      <div className="detail-layout">
        <div className="detail-visual">
          <img src={item.image} alt={item.title} />
        </div>
        <div className="detail-info">
          <div className="detail-title-row">
            <h1>{item.title}</h1>
            <Badge status={item.status} />
          </div>
          <div className="detail-price">
            <span>¥</span>
            {Number(item.price).toLocaleString('zh-CN')}
          </div>
          <div className="detail-seller">
            <Avatar user={seller} />
            <div>
              <strong>{seller?.name}</strong>
              <span>{seller?.department}</span>
            </div>
          </div>
          <dl className="detail-facts">
            <div>
              <dt>物品状态</dt>
              <dd>{item.condition || '未填写'}</dd>
            </div>
            <div>
              <dt>交接地点</dt>
              <dd>
                <MapPin size={14} />
                {item.location || '双方校内协商'}
              </dd>
            </div>
            <div>
              <dt>发布时间</dt>
              <dd>{date(item.publishedAt || item.createdAt)}</dd>
            </div>
          </dl>
          <div className="detail-description">
            <h3>关于这件好物</h3>
            <p>{item.description || '卖家暂未填写描述。'}</p>
          </div>
          {item.reason && (
            <div className="inline-notice amber">
              <Info size={17} />
              {item.reason}
            </div>
          )}
          <div className="detail-actions">
            {!user ? (
              <Button onClick={() => go('login')}>
                登录后预约 <ArrowRight size={17} />
              </Button>
            ) : own ? (
              <Button variant="secondary" onClick={() => go('mine')}>
                管理我的商品 <ArrowRight size={17} />
              </Button>
            ) : user.role === 'admin' ? (
              <Button variant="secondary" onClick={() => go('admin/items')}>
                前往商品管理
              </Button>
            ) : item.status === '在售' ? (
              <Button
                onClick={async () => {
                  if (
                    await run(
                      {
                        type: 'RESERVE',
                        version: item.version,
                        itemId,
                        requestId: requestId.current,
                      },
                      '预约成功，商品已为你占用',
                    )
                  )
                    go('reservations');
                }}
              >
                申请预约 <ArrowRight size={17} />
              </Button>
            ) : reservation ? (
              <Button onClick={() => go('reservations')}>查看我的预约</Button>
            ) : (
              <Button disabled>当前不可预约</Button>
            )}
          </div>
          {!admin && (
            <p className="detail-tip">
              <ShieldCheck size={16} />
              卖家接受后可互看联系方式，线下交接后双方确认成交。
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
