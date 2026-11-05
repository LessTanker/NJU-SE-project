import { useResource } from '../../api/useResource.js';
import { localDay } from '../../utils/format.js';
import { ArrowUpRight, Check, Clock3, Package, UsersRound } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../../app/context.js';
import { Badge, Button, Empty, Summary } from '../../components/common.jsx';
import { Modal } from '../../components/Modal.jsx';
import { money } from '../../utils/format.js';

export function AdminReviews() {
  const { state, run, askReason } = useApp();
  const today = localDay(Date.now());
  const { data: stats } = useResource('/admin?view=statistics&start=' + today + '&end=' + today);
  const [selected, setSelected] = useState(null);
  const items = state.items.filter((item) => item.status === '待审');
  const item = state.items.find((row) => row.id === selected && row.status === '待审');
  return (
    <>
      <div className="summary-cards three">
        <Summary label="待审核商品" value={items.length} Icon={Clock3} />
        <Summary
          label="当前在售"
          value={stats?.counts.reduce((sum, row) => sum + row.count, 0) || 0}
          Icon={Package}
        />
        <Summary
          label="全部用户"
          value={state.users.filter((row) => row.role === 'user').length}
          Icon={UsersRound}
        />
      </div>
      <div className="panel">
        <div className="panel-toolbar">
          <h2>
            等待你的审核 <small>{items.length}</small>
          </h2>
          <span className="muted">审核通过后自动上架</span>
        </div>
        {items.length ? (
          items.map((row) => (
            <div className="management-item" key={row.id}>
              <img src={row.image} alt="" />
              <div className="management-info">
                <strong>{row.title}</strong>
                <span>
                  {state.users.find((account) => account.id === row.sellerId)?.name} ·{' '}
                  {row.category}
                </span>
              </div>
              <strong className="table-price">¥{money(row.price)}</strong>
              <Badge status={row.status} />
              <Button variant="secondary" onClick={() => setSelected(row.id)}>
                查看并审核 <ArrowUpRight size={15} />
              </Button>
            </div>
          ))
        ) : (
          <Empty title="待审列表已经清空" description="所有好物都已得到认真对待。" />
        )}
      </div>
      {item && (
        <Modal title="商品审核" wide onClose={() => setSelected(null)}>
          <div className="review-detail">
            <img src={item.image} alt={item.title} />
            <div>
              <Badge status={item.status} />
              <h3>{item.title}</h3>
              <strong className="review-price">¥{money(item.price)}</strong>
              <p>{item.description || '未填写描述'}</p>
              <dl>
                <dt>分类 / 成色</dt>
                <dd>
                  {item.category} / {item.condition}
                </dd>
                <dt>交接地点</dt>
                <dd>{item.location}</dd>
              </dl>
            </div>
          </div>
          <div className="modal-actions">
            <Button
              variant="secondary"
              onClick={() => {
                setSelected(null);
                askReason({
                  title: '驳回商品审核',
                  description: '请说明需要修改的内容，卖家可以完善后重新提交。',
                  command: { type: 'REVIEW', itemId: item.id, approved: false },
                  confirm: '驳回并告知原因',
                });
              }}
            >
              驳回
            </Button>
            <Button
              onClick={async () => {
                if (
                  await run(
                    { type: 'REVIEW', itemId: item.id, approved: true },
                    '审核通过，商品已上架',
                  )
                )
                  setSelected(null);
              }}
            >
              <Check size={16} />
              通过并上架
            </Button>
          </div>
        </Modal>
      )}
    </>
  );
}
