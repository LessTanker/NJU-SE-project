import { useResource } from '../../api/useResource.js';
import { query } from '../../api/client.js';
import { Pagination } from '../../components/Pagination.jsx';
import { Search } from 'lucide-react';
import React, { useEffect, useState } from 'react';
import { useApp } from '../../app/context.js';
import { go } from '../../app/router.js';
import { Badge, Empty } from '../../components/common.jsx';
import { ITEM_STATES } from '../../constants.js';
import { money } from '../../utils/format.js';

export function AdminItems() {
  const { state, askReason } = useApp();
  const [status, setStatus] = useState('全部');
  const [keyword, setKeyword] = useState('');
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [status, keyword]);
  const { data, error } = useResource(
    query('/items', { admin: true, status: status === '全部' ? '' : status, q: keyword, page }),
  );
  const items = data?.rows || [];
  return (
    <div className="panel">
      <div className="panel-toolbar">
        <div className="small-search">
          <Search size={16} />
          <input
            aria-label="搜索管理商品"
            placeholder="搜索商品标题"
            value={keyword}
            onChange={(event) => setKeyword(event.target.value)}
          />
        </div>
        <select
          aria-label="筛选全部商品状态"
          value={status}
          onChange={(event) => setStatus(event.target.value)}
        >
          <option>全部</option>
          {ITEM_STATES.map((value) => (
            <option key={value}>{value}</option>
          ))}
        </select>
      </div>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>商品</th>
              <th>发布人</th>
              <th>价格</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td>
                  <div className="table-product">
                    <img src={item.image || '/images/placeholder.svg'} alt="" />
                    <div>
                      <strong>{item.title || '未命名草稿'}</strong>
                      <small>{item.category || '尚未分类'}</small>
                    </div>
                  </div>
                </td>
                <td>{state.users.find((row) => row.id === item.sellerId)?.name}</td>
                <td>¥{money(item.price)}</td>
                <td>
                  <Badge status={item.status} />
                </td>
                <td>
                  <div className="table-actions">
                    <button className="text-button" onClick={() => go('admin/items/' + item.id)}>
                      查看
                    </button>
                    {!['违规下架', '已售出'].includes(item.status) && (
                      <button
                        className="text-button danger-text"
                        onClick={() =>
                          askReason({
                            title: '违规下架商品',
                            description:
                              '下架后将取消该商品所有有效预约，记录处理原因；该状态不可自行恢复。',
                            command: { type: 'VIOLATION', itemId: item.id, version: item.version },
                            confirm: '确认违规下架',
                            danger: true,
                          })
                        }
                      >
                        违规下架
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!items.length && <Empty title={error || (data ? '没有符合条件的商品' : '正在读取商品…')} />}
      <Pagination data={data} onChange={setPage} />
    </div>
  );
}
