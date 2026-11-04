import React from 'react';
import { Button } from './common.jsx';

export function Pagination({ data, onChange }) {
  if (!data || data.total <= data.size) return null;
  return (
    <div className="pagination">
      <Button
        variant="secondary"
        disabled={data.page === 1}
        onClick={() => onChange(data.page - 1)}
      >
        上一页
      </Button>
      <span>
        第 {data.page} / {Math.ceil(data.total / data.size)} 页 · 共 {data.total} 条
      </span>
      <Button
        variant="secondary"
        disabled={data.page * data.size >= data.total}
        onClick={() => onChange(data.page + 1)}
      >
        下一页
      </Button>
    </div>
  );
}
