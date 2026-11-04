import { ArrowRight, CheckCircle2, ImagePlus, Info, ShieldCheck } from 'lucide-react';
import React, { useState } from 'react';
import { useApp } from '../app/context.js';
import { go } from '../app/router.js';
import { Button, Empty, PageTitle } from '../components/common.jsx';
import { CATEGORIES } from '../constants.js';

export function PublishPage({ itemId }) {
  const { state, user, run, notify } = useApp();
  const existing = state.items.find((item) => item.id === itemId);
  const [fields, setFields] = useState(() =>
    existing
      ? { ...existing }
      : {
          title: '',
          category: '',
          price: '',
          image: '',
          description: '',
          condition: '九成新',
          location: '学生生活区',
        },
  );
  const [reading, setReading] = useState(false);
  if (user.role !== 'user') return <Empty title="请使用普通用户账号发布商品" />;
  if (
    itemId &&
    (!existing ||
      existing.sellerId !== user.id ||
      !['草稿', '审核驳回', '已下架', '在售'].includes(existing.status))
  )
    return (
      <Empty
        title="该商品当前无法编辑"
        description="请回到我的闲置，查看最新状态。"
        action={<Button onClick={() => go('mine')}>返回我的闲置</Button>}
      />
    );
  const change = (key, value) => setFields((prev) => ({ ...prev, [key]: value }));
  const save = async (submit) => {
    if (
      await run(
        { type: 'SAVE_ITEM', itemId, fields, submit },
        submit ? '已提交审核，通过后将在校园展示' : '草稿已保存',
      )
    )
      go('mine');
  };
  const upload = async (file) => {
    if (!file) return;
    if (
      !['image/png', 'image/jpeg', 'image/webp'].includes(file.type) ||
      file.size > 2 * 1024 * 1024
    ) {
      notify('请选择 2MB 以内的 PNG、JPG 或 WebP 图片');
      return;
    }
    setReading(true);
    const reader = new FileReader();
    reader.onload = () => {
      change('image', reader.result);
      setReading(false);
    };
    reader.onerror = () => {
      notify('图片读取失败，请重试');
      setReading(false);
    };
    reader.readAsDataURL(file);
  };
  return (
    <>
      <PageTitle title={existing ? '编辑闲置' : '发布一件好物'} />
      <form
        onSubmit={(event) => {
          event.preventDefault();
          save(true);
        }}
      >
        <div className="publish-layout">
          <div className="panel form-panel">
            <h2>
              <span className="step">01</span>好物的基本信息
            </h2>
            <label className="field">
              商品标题 <em>*</em>
              <input
                maxLength={60}
                value={fields.title}
                onChange={(event) => change('title', event.target.value)}
                placeholder="例如：索尼降噪耳机，附原装收纳包"
              />
              <small>清楚的品牌、型号和物品名称，更容易被找到。</small>
            </label>
            <div className="form-grid">
              <label className="field">
                商品分类 <em>*</em>
                <select
                  value={fields.category}
                  onChange={(event) => change('category', event.target.value)}
                >
                  <option value="">请选择分类</option>
                  {CATEGORIES.map((value) => (
                    <option key={value}>{value}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                转让价格 <em>*</em>
                <div className="input-prefix">
                  <span>¥</span>
                  <input
                    inputMode="decimal"
                    value={fields.price}
                    onChange={(event) => change('price', event.target.value)}
                    placeholder="0.00"
                  />
                </div>
                <small>0.01—99999.99 元，最多两位小数</small>
              </label>
            </div>
            <div className="form-grid">
              <label className="field">
                物品成色
                <select
                  value={fields.condition}
                  onChange={(event) => change('condition', event.target.value)}
                >
                  {['全新', '近全新', '九成新', '八成新', '正常使用痕迹'].map((value) => (
                    <option key={value}>{value}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                建议交接地点
                <input
                  maxLength={40}
                  value={fields.location}
                  onChange={(event) => change('location', event.target.value)}
                  placeholder="例如：图书馆附近"
                />
              </label>
            </div>
            <label className="field">
              物品描述
              <textarea
                rows={5}
                maxLength={1200}
                value={fields.description}
                onChange={(event) => change('description', event.target.value)}
                placeholder="聊聊使用情况、配件和转让原因，也请如实说明瑕疵。"
              />
            </label>
            <h2 className="form-section-title">
              <span className="step">02</span>给好物拍张照 <em>*</em>
            </h2>
            <label className={'upload-area ' + (fields.image ? 'has-image' : '')}>
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(event) => upload(event.target.files[0])}
              />
              {fields.image ? (
                <img src={fields.image} alt="商品图片预览" />
              ) : (
                <>
                  <ImagePlus size={30} strokeWidth={1.5} />
                  <strong>{reading ? '正在读取图片…' : '点击上传商品图片'}</strong>
                  <span>PNG / JPG / WebP，单张不超过 2MB</span>
                </>
              )}
            </label>
            <button
              type="button"
              className="text-button sample-image-button"
              onClick={() => change('image', '/images/placeholder.svg')}
            >
              使用演示图片
            </button>
          </div>
          <aside className="publish-guide">
            <span className="eyebrow">A LITTLE GUIDE</span>
            <h3>
              好物，值得被
              <br />
              认真介绍。
            </h3>
            <ul>
              <li>
                <CheckCircle2 size={16} />
                一条商品对应一件物品
              </li>
              <li>
                <CheckCircle2 size={16} />
                图片清晰，瑕疵如实说明
              </li>
              <li>
                <CheckCircle2 size={16} />
                提交后先由管理员审核
              </li>
              <li>
                <CheckCircle2 size={16} />
                线下交接，双方确认成交
              </li>
            </ul>
            <div className="inline-notice">
              <Info size={17} />
              修改在售商品后会重新审核，审核期间不再公开展示。
            </div>
          </aside>
        </div>
        <div className="form-bottom">
          <span>
            <ShieldCheck size={16} />
            真实描述，是好物循环的第一步。
          </span>
          <div>
            <Button type="button" variant="ghost" onClick={() => go('mine')}>
              取消
            </Button>
            {(!existing || ['草稿', '审核驳回'].includes(existing.status)) && (
              <Button
                type="button"
                variant="secondary"
                disabled={reading}
                onClick={() => save(false)}
              >
                保存草稿
              </Button>
            )}
            <Button disabled={reading}>
              提交审核 <ArrowRight size={16} />
            </Button>
          </div>
        </div>
      </form>
    </>
  );
}
