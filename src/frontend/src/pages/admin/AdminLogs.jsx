import { useResource } from '../../api/useResource.js';
import { query } from '../../api/client.js';
import { Pagination } from '../../components/Pagination.jsx';
import { ShieldCheck } from 'lucide-react';
import React, { useEffect, useState } from 'react';
import { useApp } from '../../app/context.js';
import { Empty } from '../../components/common.jsx';
import { date } from '../../utils/format.js';

export function AdminLogs() {
  const { state } = useApp();
  const [filters, setFilters] = useState({ actor: '', type: '', start: '', end: '' });
  const invalid = filters.start && filters.end && filters.start > filters.end;
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [filters.actor, filters.type, filters.start, filters.end]);
  const { data, error } = useResource(
    invalid
      ? null
      : query('/admin', { ...filters, view: 'logs', kind: filters.type, type: undefined, page }),
  );
  const rows = data?.rows || [];
  return (
    <div className="panel">
      <div className="log-filters">
        <label className="field">
          操作人
          <select
            value={filters.actor}
            onChange={(event) => setFilters({ ...filters, actor: event.target.value })}
          >
            <option value="">全部操作人</option>
            <option value="system">系统</option>
            {state.users.map((row) => (
              <option value={row.id} key={row.id}>
                {row.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          操作类型
          <select
            value={filters.type}
            onChange={(event) => setFilters({ ...filters, type: event.target.value })}
          >
            <option value="">全部类型</option>
            {(data?.types || []).map((type) => (
              <option key={type}>{type}</option>
            ))}
          </select>
        </label>
        <label className="field">
          开始日期
          <input
            type="date"
            value={filters.start}
            onChange={(event) => setFilters({ ...filters, start: event.target.value })}
          />
        </label>
        <label className="field">
          结束日期
          <input
            type="date"
            value={filters.end}
            onChange={(event) => setFilters({ ...filters, end: event.target.value })}
          />
        </label>
      </div>
      {invalid && <p className="field-error padded">开始日期不能晚于结束日期。</p>}
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>操作时间</th>
              <th>操作人</th>
              <th>类型</th>
              <th>目标记录</th>
              <th>操作详情</th>
              <th>结果</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td className="nowrap">{date(row.at)}</td>
                <td>
                  {row.actorId === 'system'
                    ? '系统'
                    : state.users.find((user) => user.id === row.actorId)?.name}
                </td>
                <td>
                  <span className="log-type">{row.type}</span>
                </td>
                <td>
                  <code>{row.targetId}</code>
                </td>
                <td className="log-detail">{row.detail}</td>
                <td>
                  <span className={'success-text ' + (row.result === '失败' ? 'danger-text' : '')}>
                    {row.result}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <Empty title={error || (data ? '暂无匹配的日志' : '正在读取日志…')} />}
      <Pagination data={data} onChange={setPage} />
      <div className="panel-footnote">
        <ShieldCheck size={15} />
        日志只读，不提供修改和删除操作。
      </div>
    </div>
  );
}
