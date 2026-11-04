import { Package } from 'lucide-react';
import React, { useContext } from 'react';
import { AppContext } from '../app/context.js';

export function Badge({ status }) {
  const variant = ['在售', '已完成', '已售出'].includes(status)
    ? 'green'
    : ['待审', '待确认', '预约中', '已确认'].includes(status)
      ? 'amber'
      : ['审核驳回', '违规下架', '已拒绝'].includes(status)
        ? 'red'
        : 'gray';
  return (
    <span className={'badge ' + variant}>
      <i />
      {status}
    </span>
  );
}

export function Avatar({ user, size = '' }) {
  return (
    <span
      className={'avatar ' + size + (user?.role === 'admin' ? ' admin-avatar' : '')}
      role="img"
      aria-label={user?.name ? user.name + '的头像' : '默认用户头像'}
    >
      <img src="/images/avatar-default.svg" alt="" />
    </span>
  );
}

export function Button({ children, variant = 'primary', className = '', ...props }) {
  const context = useContext(AppContext);
  return (
    <button
      className={'button ' + variant + ' ' + className}
      {...props}
      disabled={props.disabled || context?.busy}
    >
      {children}
    </button>
  );
}

export function Empty({
  title = '这里还没有记录',
  description = '新的校园故事，正等着你开启。',
  action,
}) {
  return (
    <div className="empty">
      <span>
        <Package size={34} strokeWidth={1.3} />
      </span>
      <h3>{title}</h3>
      <p>{description}</p>
      {action}
    </div>
  );
}

export function PageTitle({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div>
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Summary({ label, value, Icon, suffix }) {
  return (
    <div className="summary-card">
      <div>
        <span>{label}</span>
        <strong>
          {value}
          <small>{suffix}</small>
        </strong>
      </div>
      {Icon && (
        <span className="summary-icon">
          <Icon size={22} strokeWidth={1.6} />
        </span>
      )}
    </div>
  );
}
