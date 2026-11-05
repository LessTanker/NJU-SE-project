import { useResource } from '../../api/useResource.js';
import { query } from '../../api/client.js';
import { CheckCircle2, Info, Package, UsersRound } from 'lucide-react';
import React, { useState } from 'react';
import { Summary } from '../../components/common.jsx';
import { CATEGORIES, DAY } from '../../constants.js';
import { localDay } from '../../utils/format.js';

export function AdminStats() {
  const today = localDay(Date.now());
  const [range, setRange] = useState({ start: localDay(Date.now() - DAY * 30), end: today });
  const invalid = range.start > range.end;
  const { data, error } = useResource(
    invalid || !range.start || !range.end ? null : query('/admin', { view: 'statistics', ...range }),
  );
  const counts = data?.counts || CATEGORIES.map((category) => ({ category, count: 0 }));
  const tradeCount = data?.tradeCount || 0;
  const total = counts.reduce((sum, row) => sum + row.count, 0);
  return (
    <>
      {error && (
        <p role="alert" className="field-error">
          {error}
        </p>
      )}
      <div className="summary-cards three">
        <Summary label="当前在售商品" value={total} Icon={Package} suffix="件" />
        <Summary label="区间已完成成交" value={tradeCount} Icon={CheckCircle2} suffix="笔" />
        <Summary
          label="校园普通用户"
          value={data?.activeUsers || 0}
          Icon={UsersRound}
          suffix="人"
        />
      </div>
      <div className="stats-grid">
        <div className="panel stats-panel">
          <h2>各分类当前在售数量</h2>
          <p className="muted">仅统计此刻处于“在售”状态的商品。</p>
          <div className="bar-chart">
            {counts.map((row, index) => (
              <div className="bar-row" key={row.category}>
                <span>{row.category}</span>
                <div className="bar-track">
                  <i
                    style={{
                      width: (row.count / Math.max(1, ...counts.map((c) => c.count))) * 100 + '%',
                      background: ['#315b48', '#63816a', '#8ca38a', '#abb8a0', '#c4ceb6'][index],
                    }}
                  />
                </div>
                <strong>{row.count}</strong>
              </div>
            ))}
          </div>
        </div>
        <div className="panel stats-panel">
          <h2>成交记录统计</h2>
          <p className="muted">按双方均确认交接的完成日期统计，包含起止日期。</p>
          <div className="form-grid">
            <label className="field">
              开始日期
              <input
                type="date"
                required
                value={range.start}
                onChange={(event) => setRange({ ...range, start: event.target.value })}
              />
            </label>
            <label className="field">
              结束日期
              <input
                type="date"
                required
                value={range.end}
                onChange={(event) => setRange({ ...range, end: event.target.value })}
              />
            </label>
          </div>
          {invalid || !range.start || !range.end ? (
            <p className="field-error">请选择有效日期区间，开始日期不能晚于结束日期。</p>
          ) : (
            <div className="completed-stat">
              <CheckCircle2 size={25} strokeWidth={1.4} />
              <strong>
                {tradeCount}
                <span>笔</span>
              </strong>
              <p>好物已经遇见下一位主人</p>
            </div>
          )}
        </div>
      </div>
      <div className="inline-notice stats-notice">
        <Info size={17} />
        预约中、单方确认、取消、拒绝和超时均不计为已完成成交。
      </div>
    </>
  );
}
