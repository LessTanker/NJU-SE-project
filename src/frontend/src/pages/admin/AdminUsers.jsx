import { Eye, Search, ShieldCheck } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../../app/context.js';
import { Avatar, Button, Empty } from '../../components/common.jsx';
import { Modal } from '../../components/Modal.jsx';
import { date, money } from '../../utils/format.js';

export function AdminUsers() {
  const { state, run, askReason } = useApp();
  const [keyword, setKeyword] = useState('');
  const [inspecting, setInspecting] = useState(null);
  const [reason, setReason] = useState('');
  const [inspection, setInspection] = useState(null);
  const [revealed, setRevealed] = useState(false);
  const rows = state.users.filter((row) => (row.username + row.name).includes(keyword));
  const account = state.users.find((row) => row.id === inspecting);
  return (
    <>
      <div className="panel">
        <div className="panel-toolbar">
          <h2>
            校园用户 <small>{rows.length}</small>
          </h2>
          <div className="small-search">
            <Search size={16} />
            <input
              aria-label="搜索用户"
              placeholder="搜索用户名或昵称"
              value={keyword}
              onChange={(event) => setKeyword(event.target.value)}
            />
          </div>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>用户</th>
                <th>用户名</th>
                <th>角色</th>
                <th>账号状态</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td>
                    <div className="table-user">
                      <Avatar user={row} />
                      <strong>{row.name}</strong>
                    </div>
                  </td>
                  <td>{row.username}</td>
                  <td>{row.role === 'admin' ? '授权管理员' : '普通用户'}</td>
                  <td>
                    <span className={'badge ' + (row.active ? 'green' : 'red')}>
                      <i />
                      {row.active ? '正常' : '已停用'}
                    </span>
                  </td>
                  <td>
                    <div className="table-actions">
                      {row.role !== 'admin' && (
                        <>
                          <button
                            className="text-button"
                            onClick={() => {
                              setInspecting(row.id);
                              setRevealed(false);
                              setReason('');
                            }}
                          >
                            违规核查
                          </button>
                          {row.active && (
                            <button
                              className="text-button danger-text"
                              onClick={() =>
                                askReason({
                                  title: '停用用户账号',
                                  command: { type: 'DISABLE_USER', userId: row.id },
                                  description:
                                    '账号停用后无法登录，其未完成预约将被取消，在售或预约中的自有商品将下架。已有成交保留。',
                                  confirm: '确认停用',
                                  danger: true,
                                })
                              }
                            >
                              停用
                            </button>
                          )}
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!rows.length && <Empty title="没有匹配的用户" />}
      </div>
      {account && (
        <Modal title="违规核查 · 受限资料访问" wide onClose={() => setInspecting(null)}>
          {!revealed ? (
            <form
              onSubmit={async (event) => {
                event.preventDefault();
                const result = await run(
                  { type: 'INSPECT', userId: account.id, reason },
                  '核查访问已留痕',
                );
                if (result) {
                  setInspection(result);
                  setRevealed(true);
                }
              }}
            >
              <p className="muted">
                仅因违规核查查看必要资料。本次访问会写入不可编辑的操作日志，不改变任何交易结果。
              </p>
              <label className="field">
                核查依据
                <textarea
                  required
                  rows={3}
                  value={reason}
                  onChange={(event) => setReason(event.target.value)}
                  placeholder="说明具体违规线索及资料访问的必要性"
                />
              </label>
              <div className="modal-actions">
                <Button>
                  <Eye size={16} />
                  留痕并查看资料
                </Button>
              </div>
            </form>
          ) : (
            <div className="inspection-result">
              <div className="contact-panel">
                <strong>{account.name} · 联系方式</strong>
                <p>
                  {inspection?.user.phone || '未填手机'} / {inspection?.user.wechat || '未填微信'}
                </p>
              </div>
              <h3>相关成交记录</h3>
              {(inspection?.trades || [])
                .filter((row) => row.buyerId === account.id || row.sellerId === account.id)
                .map((row) => (
                  <div className="inspection-trade" key={row.id}>
                    <strong>{row.snapshot.title}</strong>
                    <span>
                      {row.id} · ¥{money(row.price)} · {date(row.completedAt)}
                    </span>
                  </div>
                ))}
              {!(inspection?.trades || []).some(
                (row) => row.buyerId === account.id || row.sellerId === account.id,
              ) && <p className="muted">暂无已完成的成交记录。</p>}
              <p className="inline-notice">
                <ShieldCheck size={16} />
                核查仅供了解情况，不提供代确认交接或修改成交结果的入口。
              </p>
            </div>
          )}
        </Modal>
      )}
    </>
  );
}
