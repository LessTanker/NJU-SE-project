import { Check } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../app/context.js';
import { Avatar, Button, PageTitle } from '../components/common.jsx';

export function Profile() {
  const { user, run } = useApp();
  const [form, setForm] = useState({
    name: user.name,
    department: user.department,
    phone: user.phone,
    wechat: user.wechat,
  });
  return (
    <>
      <PageTitle title="个人资料" />
      <div className="profile-layout">
        <form
          className="panel form-panel"
          onSubmit={async (event) => {
            event.preventDefault();
            await run({ type: 'PROFILE', ...form }, '个人资料已保存');
          }}
        >
          <div className="profile-avatar">
            <Avatar user={user} size="large" />
            <div>
              <strong>{user.name}</strong>
            </div>
          </div>
          <div className="form-grid">
            <label className="field">
              昵称
              <input
                required
                maxLength={20}
                value={form.name}
                onChange={(event) => setForm({ ...form, name: event.target.value })}
              />
            </label>
            <label className="field">
              院系
              <input
                maxLength={40}
                value={form.department}
                onChange={(event) => setForm({ ...form, department: event.target.value })}
              />
            </label>
          </div>
          <label className="field">
            手机号码
            <input
              type="tel"
              maxLength={30}
              value={form.phone}
              onChange={(event) => setForm({ ...form, phone: event.target.value })}
              placeholder="填写用于联系的手机号"
            />
          </label>
          <label className="field">
            微信号
            <input
              maxLength={40}
              value={form.wechat}
              onChange={(event) => setForm({ ...form, wechat: event.target.value })}
              placeholder="填写用于联系的微信号"
            />
          </label>
          <Button>
            保存资料 <Check size={16} />
          </Button>
        </form>
      </div>
    </>
  );
}
