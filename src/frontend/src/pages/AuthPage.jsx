import { ArrowRight, ArrowUpRight, Leaf, UsersRound } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../app/context.js';
import { go } from '../app/router.js';
import { Button } from '../components/common.jsx';

export function AuthPage({ register = false }) {
  const { run, openDemo, state } = useApp();
  const [form, setForm] = useState({ username: '', password: '', confirm: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const submit = async (event) => {
    event.preventDefault();
    setError('');
    if (register && form.password.length < 6) {
      setError('密码至少需要 6 位字符');
      return;
    }
    if (register && form.password !== form.confirm) {
      setError('两次输入的密码不一致');
      return;
    }
    setBusy(true);
    try {
      const password = form.password;
      if (
        await run(
          { type: register ? 'REGISTER' : 'LOGIN', username: form.username, password },
          register ? '注册成功，欢迎来到南小闲plus' : '欢迎回来',
        )
      ) {
        go('market');
      }
    } catch {
      setError('连接失败，请稍后重试。');
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="auth-layout">
      <div className="auth-story">
        <span className="eyebrow">HELLO, CAMPUS.</span>
        <h1>
          新的故事，
          <br />
          从一次相遇开始。
        </h1>
        <p>
          让读完的书继续被翻阅，让喜欢的物品继续被珍惜。
          <br />
          欢迎加入校园好物循环计划。
        </p>
        <img src="/images/books.svg" alt="等待被再次阅读的书籍" />
        <span>
          <Leaf size={16} />
          把用过的喜欢，交给需要的同学。
        </span>
      </div>
      <div className="auth-form">
        <span className="eyebrow">{register ? 'JOIN THE CIRCLE' : 'WELCOME BACK'}</span>
        <h2>{register ? '成为校园新朋友' : '很高兴，再见到你'}</h2>
        <p>{register ? '普通账号即可同时买卖商品。' : '登录后，继续你的校园好物故事。'}</p>
        <form onSubmit={submit}>
          <label className="field">
            用户名
            <input
              autoComplete="username"
              required
              maxLength={20}
              value={form.username}
              onChange={(event) => setForm({ ...form, username: event.target.value })}
              placeholder="请输入用户名"
            />
          </label>
          <label className="field">
            密码
            <input
              type="password"
              required
              autoComplete={register ? 'new-password' : 'current-password'}
              value={form.password}
              onChange={(event) => setForm({ ...form, password: event.target.value })}
              placeholder={register ? '至少 6 位字符' : '请输入密码'}
            />
          </label>
          {register && (
            <label className="field">
              确认密码
              <input
                type="password"
                required
                autoComplete="new-password"
                value={form.confirm}
                onChange={(event) => setForm({ ...form, confirm: event.target.value })}
                placeholder="请再次输入密码"
              />
            </label>
          )}
          {error && (
            <p className="field-error" role="alert">
              {error}
            </p>
          )}
          <Button disabled={busy}>
            {busy ? '正在处理…' : register ? '注册并开启故事' : '登录'}
            <ArrowRight size={17} />
          </Button>
        </form>
        <p className="auth-switch">
          {register ? '已经有账号？' : '第一次来到这里？'}
          <a href={register ? '#/login' : '#/register'}>{register ? '去登录' : '注册账号'}</a>
        </p>
        {state.demo && (
          <button className="demo-login" onClick={openDemo}>
            <UsersRound size={16} />
            使用演示账号体验各角色
            <ArrowUpRight size={14} />
          </button>
        )}
      </div>
    </div>
  );
}
