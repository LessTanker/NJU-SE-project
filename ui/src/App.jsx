import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import {
  ArrowUpRight, ArrowRight, ArrowLeft, Plus, Search, ChevronDown, Check,
  CheckCircle2, Clock3, BookOpen, Laptop, Leaf, Bike, Shirt, Grid2X2, LayoutDashboard,
  Package, CalendarDays, ReceiptText, Settings2, LogOut, UserRound, ShieldCheck,
  ClipboardCheck, UsersRound, ScrollText, ChartNoAxesCombined, X, Upload, MapPin,
  SlidersHorizontal, Recycle as Recycling, Info, Eye, AlertCircle, ImagePlus, Menu, Sparkles,
} from 'lucide-react';
import { CATEGORIES, ITEM_STATES, RESERVATION_STATES, DAY, applyCommand, canSeeContact,
  canSeeItem, currentUser, hashPassword, makeSeed, readState, recordFailure } from './domain.mjs';

const Context = createContext(null);
const useApp = () => useContext(Context);
const money = value => Number(value).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const date = value => value ? new Date(value).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }) : '—';
const localDay = value => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(value);
const go = path => { window.location.hash = '/' + path; window.scrollTo({ top: 0, behavior: 'instant' }); };
const categoryIcons = [Laptop, BookOpen, Leaf, Bike, Shirt];
function useRoute() {
  const [route, setRoute] = useState(window.location.hash.slice(2) || 'market');
  useEffect(() => { const handler = () => setRoute(window.location.hash.slice(2) || 'market'); window.addEventListener('hashchange', handler); return () => window.removeEventListener('hashchange', handler); }, []);
  return route;
}
function Badge({ status }) {
  const variant = ['在售', '已完成', '已售出'].includes(status) ? 'green' : ['待审', '待确认', '预约中', '已确认'].includes(status) ? 'amber' : ['审核驳回', '违规下架', '已拒绝'].includes(status) ? 'red' : 'gray';
  return <span className={'badge ' + variant}><i />{status}</span>;
}
function Avatar({ user, size = '' }) { return <span className={'avatar ' + size + (user?.role === 'admin' ? ' admin-avatar' : '')} role="img" aria-label={user?.name ? user.name + '的头像' : '默认用户头像'}><img src="/images/avatar-default.svg" alt="" /></span>; }
function WhaleMark() {
  return <svg width="32" height="32" viewBox="0 0 44 40" fill="none" aria-hidden="true">
    <path d="M4 24c0-6.2 5-10 11.5-10 7 0 9.5 5 13 9.1 2.5-.7 4.1-2.2 4.8-4.8-2.5-.7-3.7-2.4-3.7-4.9 3 .1 5.2 1.4 6.4 3.8 1.3-2.2 3.1-3.3 5.5-3.3-.1 3.8-1.7 6.1-4.5 7.1C35.7 29.1 28.2 34 18.5 34 10.8 34 4 30.4 4 24Z" fill="currentColor" />
    <circle cx="11" cy="22" r="1.4" fill="white" />
    <path d="M6.5 27c3.5 3 8.2 4.3 13.4 3.7M21 24.5l-1 4.5 4-2" stroke="white" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M15 10V7m0 0c0-4-5-4-5-1m5 1c0-4 5-4 5-1" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
  </svg>;
}
function Button({ children, variant = 'primary', className = '', ...props }) { return <button className={'button ' + variant + ' ' + className} {...props}>{children}</button>; }
function Empty({ title = '这里还没有记录', description = '新的校园故事，正等着你开启。', action }) { return <div className="empty"><span><Package size={34} strokeWidth={1.3} /></span><h3>{title}</h3><p>{description}</p>{action}</div>; }
function PageTitle({ eyebrow, title, description, action }) { return <div className="page-heading"><div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{action}</div>; }
function Modal({ title, children, onClose, wide = false }) {
  const ref = useRef(null);
  const closeRef = useRef(onClose); closeRef.current = onClose;
  useEffect(() => {
    const previous = document.activeElement;
    ref.current?.showModal();
    const dialog = ref.current;
    const cancel = event => { event.preventDefault(); closeRef.current(); };
    dialog.addEventListener('cancel', cancel);
    return () => { dialog.removeEventListener('cancel', cancel); if (dialog.open) dialog.close(); previous?.focus?.(); };
  }, []);
  return <dialog ref={ref} className={'modal ' + (wide ? 'wide' : '')} aria-label={title}><div className="modal-title"><h2>{title}</h2><button className="icon-button" aria-label="关闭弹窗" onClick={onClose}><X size={20} /></button></div>{children}</dialog>;
}
function ReasonModal({ config, onClose }) {
  const { run } = useApp();
  const [reason, setReason] = useState('');
  return <Modal title={config.title} onClose={onClose}><p className="muted">{config.description}</p><form onSubmit={event => { event.preventDefault(); if (run({ ...config.command, reason }, config.success || '操作已完成')) onClose(); }}><label className="field">{config.optional ? '原因（选填）' : '处理原因'}<textarea required={!config.optional} maxLength={300} rows={4} value={reason} onChange={event => setReason(event.target.value)} placeholder="说明具体原因，方便相关同学了解处理结果" /></label><div className="modal-actions"><Button type="button" variant="secondary" onClick={onClose}>暂不操作</Button><Button variant={config.danger ? 'danger' : 'primary'}>{config.confirm || '确认提交'}</Button></div></form></Modal>;
}

export default function App() {
  const [state, setState] = useState(() => readState(window.localStorage));
  const stateRef = useRef(state);
  const [notice, setNotice] = useState(null);
  const [reasonConfig, setReasonConfig] = useState(null);
  const [showDemo, setShowDemo] = useState(false);
  const route = useRoute();
  const user = currentUser(state);
  function run(command, message) {
    try {
      const next = applyCommand(stateRef.current, command);
      stateRef.current = next; setState(next);
      if (message) setNotice({ message, error: false });
      return true;
    } catch (error) {
      const next = recordFailure(stateRef.current, command, error.message);
      stateRef.current = next; setState(next);
      setNotice({ message: error.message, error: true }); return false;
    }
  }
  useEffect(() => {
    try { window.localStorage.setItem('shiguang-campus-v1', JSON.stringify(state)); }
    catch { setNotice({ message: '浏览器存储空间不足，本次修改暂未保存；请减少大图片或重置演示数据。', error: true }); }
  }, [state]);
  useEffect(() => { const timer = setInterval(() => run({ type: 'TICK' }), 30000); return () => clearInterval(timer); }, []);
  useEffect(() => { if (!notice) return; const timer = setTimeout(() => setNotice(null), 5500); return () => clearTimeout(timer); }, [notice]);
  useEffect(() => { document.title = '南小闲plus'; }, [route]);
  const context = { state, user, run, route, notify: message => setNotice({ message, error: false }), askReason: setReasonConfig, openDemo: () => setShowDemo(true) };
  const isPublic = route === 'market' || route.startsWith('item/') || route === 'login' || route === 'register';
  const adminRoute = route.startsWith('admin');
  let page;
  if (route === 'market') page = <Marketplace />;
  else if (route.startsWith('item/')) page = <ItemDetail itemId={route.split('/')[1]} />;
  else if (route === 'login' || route === 'register' || (!user && !isPublic)) page = <AuthPage register={route === 'register'} />;
  else if (adminRoute && user?.role !== 'admin') page = <Empty title="这是管理员工作台" description="请使用已授权的管理员账号登录。" action={<Button onClick={() => setShowDemo(true)}>选择演示账号</Button>} />;
  else if (adminRoute) page = <Workbench admin><AdminPage section={route.split('/')[1] || 'review'} /></Workbench>;
  else if (route === 'publish' || route.startsWith('edit/')) page = <Workbench><PublishPage key={route} itemId={route.split('/')[1]} /></Workbench>;
  else if (route === 'mine') page = <Workbench><MyItems /></Workbench>;
  else if (route === 'reservations') page = <Workbench><Reservations /></Workbench>;
  else if (route === 'trades') page = <Workbench><Trades /></Workbench>;
  else if (route === 'profile') page = <Workbench><Profile /></Workbench>;
  else page = <Empty title="页面暂未找到" action={<Button onClick={() => go('market')}>回到逛一逛</Button>} />;
  return <Context.Provider value={context}><Header /><main className={route === 'market' ? 'market-main' : 'app-main'}>{page}</main>{notice && <div role={notice.error ? 'alert' : 'status'} className={'toast ' + (notice.error ? 'error' : '')}>{notice.error ? <AlertCircle size={19} /> : <CheckCircle2 size={19} />}{notice.message}<button aria-label="关闭提示" onClick={() => setNotice(null)}><X size={16} /></button></div>}{reasonConfig && <ReasonModal config={reasonConfig} onClose={() => setReasonConfig(null)} />}{showDemo && <DemoModal onClose={() => setShowDemo(false)} onReset={() => { const next = makeSeed(); stateRef.current = next; setState(next); setShowDemo(false); setNotice({ message: '演示数据已恢复', error: false }); go('market'); }} />}</Context.Provider>;
}

function Header() {
  const { user, run, route, openDemo } = useApp();
  const [menuOpen, setMenuOpen] = useState(false);
  useEffect(() => setMenuOpen(false), [route]);
  return <header className="site-header"><div className="header-inner"><a className="brand" href="#/market"><span className="brand-mark"><WhaleMark /></span><span>南小闲<span className="brand-light brand-plus">plus</span></span></a><nav className="top-nav" aria-label="主导航">{[['market', '逛一逛'], ['mine', '我的闲置'], ['reservations', '我的预约'], ['trades', '我的交易']].map(([path, label]) => <a key={path} className={route === path || (path === 'market' && route.startsWith('item/')) ? 'active' : ''} href={'#/' + path}>{label}</a>)}</nav><div className="header-actions">{user?.role === 'admin' ? <Button variant="secondary" onClick={() => go('admin/review')}><LayoutDashboard size={16} />管理后台</Button> : <Button className="publish-trigger" onClick={() => go(user ? 'publish' : 'login')}><Plus size={20} aria-hidden="true" />发布闲置</Button>}<div className="account-menu"><button className="account-trigger" aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)} aria-label="账号菜单"><Avatar user={user} /></button>{menuOpen && <div className="dropdown"><strong>{user?.name || '欢迎来到南小闲plus'}</strong>{user && <button onClick={() => go('profile')}><Settings2 size={15} />个人资料</button>}<button onClick={() => { openDemo(); setMenuOpen(false); }}><UsersRound size={15} />演示账号</button>{user ? <button onClick={() => { run({ type: 'LOGOUT' }, '已退出登录'); setMenuOpen(false); go('market'); }}><LogOut size={15} />退出登录</button> : <button onClick={() => go('login')}><UserRound size={15} />登录 / 注册</button>}</div>}</div></div></div></header>;
}

function Marketplace() {
  const { state } = useApp();
  const [category, setCategory] = useState('全部');
  const [keyword, setKeyword] = useState('');
  const [query, setQuery] = useState('');
  const [showSearch, setShowSearch] = useState(false);
  const [range, setRange] = useState({ min: '', max: '' });
  const [showPrice, setShowPrice] = useState(false);
  const [priceDraft, setPriceDraft] = useState({ min: '', max: '' });
  const [sort, setSort] = useState('new');
  const [error, setError] = useState('');
  const items = state.items.filter(item => item.status === '在售' && (category === '全部' || item.category === category) && (item.title + item.description).toLowerCase().includes(query.toLowerCase()) && (range.min === '' || item.price >= +range.min) && (range.max === '' || item.price <= +range.max)).sort((a, b) => sort === 'low' ? a.price - b.price : sort === 'high' ? b.price - a.price : b.publishedAt - a.publishedAt);
  return <><section className="hero"><div className="hero-copy"><h1>让闲置，遇见<br /><span>下一段校园时光。</span></h1><p>一本读完的书，一辆陪你上课的单车。<br />把用过的喜欢，交给下一位需要的同学。</p></div><div className="hero-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="hero-product hero-books"><img src="/images/books.svg" alt="" /></div><div className="hero-product hero-headphones"><img src="/images/headphones.svg" alt="" /></div><span className="hero-spark">✳</span></div></section><section id="goods" className="goods-section"><div className="filter-row"><div className="category-tabs">{['全部', ...CATEGORIES].map((label, index) => { const Icon = index ? categoryIcons[index - 1] : Grid2X2; return <button key={label} className={category === label ? 'selected' : ''} onClick={() => setCategory(label)}><Icon size={16} />{label}</button>; })}</div><div className="filter-controls"><div className="price-filter"><button className={'filter-button ' + (range.min || range.max ? 'applied' : '')} onClick={() => setShowPrice(!showPrice)}><SlidersHorizontal size={15} />价格范围<ChevronDown size={13} /></button>{showPrice && <form className="filter-popover" onSubmit={event => { event.preventDefault(); if ((priceDraft.min !== '' && +priceDraft.min < 0) || (priceDraft.max !== '' && +priceDraft.max < 0) || (priceDraft.min !== '' && priceDraft.max !== '' && +priceDraft.min > +priceDraft.max)) { setError('请输入有效价格区间，最低价不能高于最高价'); return; } setRange(priceDraft); setError(''); setShowPrice(false); }}><strong>价格区间（元）</strong><div><input aria-label="最低价" placeholder="最低价" type="number" step="0.01" value={priceDraft.min} onChange={event => setPriceDraft({ ...priceDraft, min: event.target.value })} /><span>—</span><input aria-label="最高价" placeholder="最高价" type="number" step="0.01" value={priceDraft.max} onChange={event => setPriceDraft({ ...priceDraft, max: event.target.value })} /></div>{error && <p className="field-error">{error}</p>}<Button>应用筛选</Button></form>}</div><div className="sort-filter"><select aria-label="商品排序" value={sort} onChange={event => setSort(event.target.value)}><option value="new">最新发布</option><option value="low">价格从低到高</option><option value="high">价格从高到低</option></select><ChevronDown size={16} aria-hidden="true" /></div><button className="search-trigger" type="button" aria-label="搜索校园好物" title="搜索" aria-haspopup="dialog" aria-expanded={showSearch} onClick={() => setShowSearch(true)}><Search size={20} aria-hidden="true" /></button>{showSearch && <Modal title="搜索校园好物" onClose={() => setShowSearch(false)}><form onSubmit={event => { event.preventDefault(); setQuery(keyword); setShowSearch(false); }}><label className="field">关键词<input autoFocus aria-label="搜索关键词" value={keyword} onChange={event => setKeyword(event.target.value)} /></label><div className="modal-actions"><Button type="submit"><Search size={17} aria-hidden="true" />搜索</Button></div></form></Modal>}</div></div>{(query || range.min || range.max || category !== '全部') && <div className="results-line"><button onClick={() => { setCategory('全部'); setQuery(''); setKeyword(''); setRange({ min: '', max: '' }); setPriceDraft({ min: '', max: '' }); }}>清除筛选 <X size={13} /></button></div>}{items.length ? <div className="product-grid">{items.map(item => <ProductCard key={item.id} item={item} />)}</div> : <Empty title="暂无符合条件的商品" description="换一个关键词或筛选条件试试看。" />}</section></>;
}
function ProductCard({ item }) {
  const { user } = useApp();
  return <a className="product-card" href={'#/item/' + item.id}><div className="product-image"><img loading="lazy" src={item.image} alt={item.title} /><span className="condition-tag">{item.condition || '闲置好物'}</span>{item.sellerId === user?.id && <span className="my-tag" role="img" aria-label="我的商品" title="我的商品"><UserRound size={16} aria-hidden="true" /></span>}<span className="product-image-arrow"><ArrowUpRight size={18} /></span></div><div className="product-body"><h3>{item.title}</h3><div className="price-row"><strong><small>¥</small>{Number(item.price).toLocaleString('zh-CN')}</strong></div></div></a>;
}

function ItemDetail({ itemId }) {
  const { state, user, run } = useApp();
  const current = state.items.find(row => row.id === itemId);
  const historicalReservation = state.reservations.find(row => row.itemId === itemId && row.buyerId === user?.id);
  const historicalView = current && current.status !== '在售' && current.sellerId !== user?.id && user?.role !== 'admin' && historicalReservation;
  const item = historicalView ? { ...historicalReservation.snapshot, status: current.status } : current;
  const requestId = useRef(crypto.randomUUID());
  if (!item || !canSeeItem(state, itemId)) return <Empty title="商品暂不可公开查看" description="商品可能已被预约、下架，或正在审核；参与者可在个人记录中查看。" action={<Button onClick={() => go('market')}>继续逛逛</Button>} />;
  const seller = state.users.find(row => row.id === item.sellerId);
  const own = user?.id === item.sellerId;
  const reservation = state.reservations.find(row => row.itemId === item.id && row.buyerId === user?.id);
  return <div className="detail-page"><div className="detail-layout"><div className="detail-visual"><img src={item.image} alt={item.title} /></div><div className="detail-info"><div className="detail-title-row"><h1>{item.title}</h1><Badge status={item.status} /></div><div className="detail-price"><span>¥</span>{Number(item.price).toLocaleString('zh-CN')}</div><div className="detail-seller"><Avatar user={seller} /><div><strong>{seller?.name}</strong><span>{seller?.department}</span></div></div><dl className="detail-facts"><div><dt>物品状态</dt><dd>{item.condition || '未填写'}</dd></div><div><dt>交接地点</dt><dd><MapPin size={14} />{item.location || '双方校内协商'}</dd></div><div><dt>发布时间</dt><dd>{date(item.publishedAt || item.createdAt)}</dd></div></dl><div className="detail-description"><h3>关于这件好物</h3><p>{item.description || '卖家暂未填写描述。'}</p></div>{item.reason && <div className="inline-notice amber"><Info size={17} />{item.reason}</div>}<div className="detail-actions">{!user ? <Button onClick={() => go('login')}>登录后预约 <ArrowRight size={17} /></Button> : own ? <Button variant="secondary" onClick={() => go('mine')}>管理我的商品 <ArrowRight size={17} /></Button> : user.role === 'admin' ? <Button variant="secondary" onClick={() => go('admin/items')}>前往商品管理</Button> : item.status === '在售' ? <Button onClick={() => { if (run({ type: 'RESERVE', itemId, requestId: requestId.current }, '预约成功，商品已为你占用')) go('reservations'); }}>申请预约 <ArrowRight size={17} /></Button> : reservation ? <Button onClick={() => go('reservations')}>查看我的预约</Button> : <Button disabled>当前不可预约</Button>}</div><p className="detail-tip"><ShieldCheck size={16} />卖家接受后可互看联系方式，线下交接后双方确认成交。</p></div></div></div>;
}

const personalNav = [
  ['mine', '我的闲置', Package], ['reservations', '我的预约', CalendarDays], ['trades', '我的交易', ReceiptText], ['profile', '个人资料', UserRound],
];
const adminNav = [
  ['admin/review', '商品审核', ClipboardCheck], ['admin/items', '商品管理', Package], ['admin/users', '用户管理', UsersRound], ['admin/logs', '操作日志', ScrollText], ['admin/stats', '业务统计', ChartNoAxesCombined],
];
function Workbench({ children, admin = false }) {
  const { user, route, state } = useApp();
  return <div className={admin ? 'workbench' : 'workbench personal-workbench'}><aside className="sidebar">{admin && <span className="sidebar-label">CAMPUS CONSOLE</span>}<div className="sidebar-person"><Avatar user={user} size="large" /><strong>{user?.name}</strong>{admin && <span>校园管理工作台</span>}</div><nav aria-label={admin ? '管理导航' : '个人中心导航'}>{(admin ? adminNav : personalNav).map(([path, label, Icon]) => <a key={path} className={route === path ? 'active' : ''} href={'#/' + path}><Icon size={18} />{label}{path === 'admin/review' && <small>{state.items.filter(item => item.status === '待审').length}</small>}</a>)}</nav></aside><section className="workspace-content">{children}</section></div>;
}
function MyItems() {
  const { state, user, run } = useApp();
  const [status, setStatus] = useState('全部');
  const ownItems = state.items.filter(item => item.sellerId === user.id).sort((a, b) => b.createdAt - a.createdAt);
  const items = ownItems.filter(item => status === '全部' || item.status === status);
  return <><PageTitle title="我的闲置" action={<Button onClick={() => go('publish')}><Plus size={16} />发布闲置</Button>} /><div className="summary-cards"><Summary label="全部闲置" value={ownItems.length} Icon={Package} /><Summary label="正在流转" value={ownItems.filter(item => item.status === '在售').length} Icon={Recycling} /><Summary label="等待审核" value={ownItems.filter(item => item.status === '待审').length} Icon={Clock3} /><Summary label="已经售出" value={ownItems.filter(item => item.status === '已售出').length} Icon={CheckCircle2} /></div><div className="panel"><div className="panel-toolbar"><h2>商品记录 <small>{items.length}</small></h2><select aria-label="筛选我的商品状态" value={status} onChange={event => setStatus(event.target.value)}><option>全部</option>{ITEM_STATES.map(value => <option key={value}>{value}</option>)}</select></div>{items.length ? <div className="item-list">{items.map(item => <div className="management-item" key={item.id}><img src={item.image || '/images/placeholder.svg'} alt="" /><div className="management-info"><strong>{item.title || '未命名草稿'}</strong><span>{item.category || '尚未分类'} · {date(item.createdAt)}</span>{item.reason && <p className="reason-text">{item.reason}</p>}</div><strong className="table-price">¥{money(item.price)}</strong><Badge status={item.status} /><div className="row-actions">{['草稿', '审核驳回', '已下架', '在售'].includes(item.status) && <Button variant="secondary" onClick={() => go('edit/' + item.id)}>{['在售', '已下架'].includes(item.status) ? '编辑并重审' : '编辑'}</Button>}{item.status === '待审' && <Button variant="secondary" onClick={() => run({ type: 'WITHDRAW', itemId: item.id }, '已撤回为草稿')}>撤回审核</Button>}{item.status === '在售' && <button className="text-button" onClick={() => run({ type: 'OFFSHELF', itemId: item.id }, '商品已下架')}>下架</button>}{item.status === '预约中' && <Button variant="secondary" onClick={() => go('reservations')}>处理预约</Button>}{item.status === '已售出' && <button className="text-button" onClick={() => go('trades')}>成交记录</button>}</div></div>)}</div> : <Empty title="暂无该状态的商品" />}</div></>;
}
function Summary({ label, value, Icon, suffix }) { return <div className="summary-card"><div><span>{label}</span><strong>{value}<small>{suffix}</small></strong></div>{Icon && <span className="summary-icon"><Icon size={22} strokeWidth={1.6} /></span>}</div>; }
function PublishPage({ itemId }) {
  const { state, user, run, notify } = useApp();
  const existing = state.items.find(item => item.id === itemId);
  const [fields, setFields] = useState(() => existing ? { ...existing } : { title: '', category: '', price: '', image: '', description: '', condition: '九成新', location: '学生生活区' });
  const [reading, setReading] = useState(false);
  if (user.role !== 'user') return <Empty title="请使用普通用户账号发布商品" />;
  if (itemId && (!existing || existing.sellerId !== user.id || !['草稿', '审核驳回', '已下架', '在售'].includes(existing.status))) return <Empty title="该商品当前无法编辑" description="请回到我的闲置，查看最新状态。" action={<Button onClick={() => go('mine')}>返回我的闲置</Button>} />;
  const change = (key, value) => setFields(prev => ({ ...prev, [key]: value }));
  const save = submit => { if (run({ type: 'SAVE_ITEM', itemId, fields, submit }, submit ? '已提交审核，通过后将在校园展示' : '草稿已保存')) go('mine'); };
  const upload = async file => {
    if (!file) return;
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 2 * 1024 * 1024) { notify('请选择 2MB 以内的 PNG、JPG 或 WebP 图片'); return; }
    setReading(true);
    const reader = new FileReader();
    reader.onload = () => { change('image', reader.result); setReading(false); };
    reader.onerror = () => { notify('图片读取失败，请重试'); setReading(false); };
    reader.readAsDataURL(file);
  };
  return <><PageTitle title={existing ? '编辑闲置' : '发布一件好物'} /><form onSubmit={event => { event.preventDefault(); save(true); }}><div className="publish-layout"><div className="panel form-panel"><h2><span className="step">01</span>好物的基本信息</h2><label className="field">商品标题 <em>*</em><input maxLength={60} value={fields.title} onChange={event => change('title', event.target.value)} placeholder="例如：索尼降噪耳机，附原装收纳包" /><small>清楚的品牌、型号和物品名称，更容易被找到。</small></label><div className="form-grid"><label className="field">商品分类 <em>*</em><select value={fields.category} onChange={event => change('category', event.target.value)}><option value="">请选择分类</option>{CATEGORIES.map(value => <option key={value}>{value}</option>)}</select></label><label className="field">转让价格 <em>*</em><div className="input-prefix"><span>¥</span><input inputMode="decimal" value={fields.price} onChange={event => change('price', event.target.value)} placeholder="0.00" /></div><small>0.01—99999.99 元，最多两位小数</small></label></div><div className="form-grid"><label className="field">物品成色<select value={fields.condition} onChange={event => change('condition', event.target.value)}>{['全新', '近全新', '九成新', '八成新', '正常使用痕迹'].map(value => <option key={value}>{value}</option>)}</select></label><label className="field">建议交接地点<input maxLength={40} value={fields.location} onChange={event => change('location', event.target.value)} placeholder="例如：图书馆附近" /></label></div><label className="field">物品描述<textarea rows={5} maxLength={1200} value={fields.description} onChange={event => change('description', event.target.value)} placeholder="聊聊使用情况、配件和转让原因，也请如实说明瑕疵。" /></label><h2 className="form-section-title"><span className="step">02</span>给好物拍张照 <em>*</em></h2><label className={'upload-area ' + (fields.image ? 'has-image' : '')}><input type="file" accept="image/png,image/jpeg,image/webp" onChange={event => upload(event.target.files[0])} />{fields.image ? <img src={fields.image} alt="商品图片预览" /> : <><ImagePlus size={30} strokeWidth={1.5} /><strong>{reading ? '正在读取图片…' : '点击上传商品图片'}</strong><span>PNG / JPG / WebP，单张不超过 2MB</span></>}</label><button type="button" className="text-button sample-image-button" onClick={() => change('image', '/images/placeholder.svg')}>使用演示图片</button></div><aside className="publish-guide"><span className="eyebrow">A LITTLE GUIDE</span><h3>好物，值得被<br />认真介绍。</h3><ul><li><CheckCircle2 size={16} />一条商品对应一件物品</li><li><CheckCircle2 size={16} />图片清晰，瑕疵如实说明</li><li><CheckCircle2 size={16} />提交后先由管理员审核</li><li><CheckCircle2 size={16} />线下交接，双方确认成交</li></ul><div className="inline-notice"><Info size={17} />修改在售商品后会重新审核，审核期间不再公开展示。</div></aside></div><div className="form-bottom"><span><ShieldCheck size={16} />真实描述，是好物循环的第一步。</span><div><Button type="button" variant="ghost" onClick={() => go('mine')}>取消</Button>{(!existing || ['草稿', '审核驳回'].includes(existing.status)) && <Button type="button" variant="secondary" disabled={reading} onClick={() => save(false)}>保存草稿</Button>}<Button disabled={reading}>提交审核 <ArrowRight size={16} /></Button></div></div></form></>;
}

function Reservations() {
  const { state, user } = useApp();
  const [direction, setDirection] = useState('buy');
  const [status, setStatus] = useState('全部');
  const rows = state.reservations.filter(row => (direction === 'buy' ? row.buyerId : row.sellerId) === user.id && (status === '全部' || row.status === status));
  return <><PageTitle title="我的预约" /><div className="panel-toolbar reservation-toolbar"><div className="segmented"><button className={direction === 'buy' ? 'active' : ''} onClick={() => setDirection('buy')}>我发出的预约</button><button className={direction === 'sell' ? 'active' : ''} onClick={() => setDirection('sell')}>我收到的预约{state.reservations.some(row => row.sellerId === user.id && row.status === '待确认') && <i />}</button></div><select aria-label="筛选预约状态" value={status} onChange={event => setStatus(event.target.value)}><option>全部</option>{RESERVATION_STATES.map(value => <option key={value}>{value}</option>)}</select></div>{rows.length ? <div className="reservation-list">{rows.map(row => <ReservationCard key={row.id} reservation={row} />)}</div> : <Empty title="暂无相关预约" description="喜欢的好物，可以从一次预约开始。" action={<Button variant="secondary" onClick={() => go('market')}>去逛一逛</Button>} />}</>;
}
function ReservationCard({ reservation: r }) {
  const { state, user, run, askReason } = useApp();
  const buyer = state.users.find(row => row.id === r.buyerId);
  const seller = state.users.find(row => row.id === r.sellerId);
  const isSeller = user.id === r.sellerId;
  const other = isSeller ? buyer : seller;
  const remaining = Math.max(0, Math.ceil((r.createdAt + DAY - Date.now()) / 60000));
  const confirmed = isSeller ? r.sellerConfirmedAt : r.buyerConfirmedAt;
  return <article className="reservation-card"><div className="record-header"><span>预约编号 <b>{r.id}</b><span className="record-date">{date(r.createdAt)}</span></span><Badge status={r.status} /></div><div className="reservation-main"><a className="record-product" href={'#/item/' + r.itemId}><img src={r.snapshot.image} alt="" /><div><h3>{r.snapshot.title}</h3><p>{r.snapshot.category} · {r.snapshot.condition}</p><strong>¥{money(r.price)}<span>预约时价格</span></strong></div></a><div className="reservation-person"><span>{isSeller ? '预约同学' : '卖家同学'}</span><div><Avatar user={other} /><strong>{other?.name}</strong></div></div></div><div className="progress-track">{[['申请预约', true], ['卖家接受', !!r.acceptedAt], ['双方确认交接', r.status === '已完成']].map(([label, completed], index) => <div className={completed ? 'complete' : ''} key={label}><span>{completed ? <Check size={13} /> : index + 1}</span>{label}</div>)}</div>{r.status === '待确认' && <div className="reservation-notice"><Clock3 size={16} />{isSeller ? '请及时处理预约' : '等待卖家接受预约'}<strong>剩余 {Math.floor(remaining / 60)} 小时 {remaining % 60} 分钟</strong><span>接受后，双方才可互看联系方式。</span></div>}{canSeeContact(r) && <div className="contact-panel"><div><UserRound size={17} /><strong>对方联系方式</strong><span>{other?.phone ? '手机：' + other.phone : ''}{other?.phone && other?.wechat ? ' · ' : ''}{other?.wechat ? '微信：' + other.wechat : ''}</span></div>{r.status === '已确认' && <p>请自行约定线下交接时间，检查物品后分别确认交接。</p>}</div>}{r.acceptedAt && <div className="confirmation-row"><span className={r.buyerConfirmedAt ? 'confirmed' : ''}><CheckCircle2 size={15} />买家{r.buyerConfirmedAt ? '已确认 · ' + date(r.buyerConfirmedAt) : '待确认交接'}</span><span className={r.sellerConfirmedAt ? 'confirmed' : ''}><CheckCircle2 size={15} />卖家{r.sellerConfirmedAt ? '已确认 · ' + date(r.sellerConfirmedAt) : '待确认交接'}</span></div>}{r.reason && <p className="record-reason"><Info size={15} />{r.reason}</p>}<div className="record-bottom"><span>{r.status === '已完成' ? '交接完成，感谢让好物继续发光。' : r.status === '已确认' ? '双方均确认后才会完成成交；单方确认后仍可取消。' : '仅记录线下交易，不涉及在线支付。'}</span><div>{['待确认', '已确认'].includes(r.status) && <button className="text-button muted" onClick={() => askReason({ title: '取消本次预约', optional: true, command: { type: 'CANCEL', reservationId: r.id }, description: '无需对方同意；取消后正常商品将恢复在售，双方联系方式停止展示。', confirm: '确认取消', danger: true })}>取消预约</button>}{r.status === '待确认' && isSeller && <><Button variant="secondary" onClick={() => askReason({ title: '拒绝预约', optional: true, command: { type: 'REJECT', reservationId: r.id }, description: '拒绝后商品将恢复在售。', confirm: '确认拒绝' })}>拒绝</Button><Button onClick={() => run({ type: 'ACCEPT', reservationId: r.id }, '已接受预约，可以与对方约定线下交接')}>接受预约</Button></>}{r.status === '已确认' && <Button disabled={!!confirmed} onClick={() => askReason({ title: '确认已经线下交接', optional: true, command: { type: 'CONFIRM', reservationId: r.id }, description: '请确认你已检查并完成物品交接。双方均确认后，系统才会生成成交记录。', confirm: '我已完成交接', success: '交接确认已保存，请查看最新成交状态' })}>{confirmed ? '你已确认，等待对方' : '确认线下交接'}</Button>}{r.status === '已完成' && <Button variant="secondary" onClick={() => go('trades')}>查看成交记录</Button>}</div></div></article>;
}
function Trades() {
  const { state, user } = useApp();
  const [direction, setDirection] = useState('all');
  const rows = state.trades.filter(row => (row.buyerId === user.id || row.sellerId === user.id) && (direction === 'all' || (direction === 'buy' ? row.buyerId : row.sellerId) === user.id));
  return <><PageTitle title="我的交易" /><div className="panel"><div className="panel-toolbar"><h2>已完成的交易 <small>{rows.length}</small></h2><select aria-label="交易方向" value={direction} onChange={event => setDirection(event.target.value)}><option value="all">全部交易</option><option value="buy">我买到的</option><option value="sell">我卖出的</option></select></div>{rows.length ? rows.map(row => <article className="trade-card" key={row.id}><div className="record-header"><span>成交编号 <b>{row.id}</b> · 原预约 {row.reservationId}</span><Badge status="已完成" /></div><div className="reservation-main"><a className="record-product" href={'#/item/' + row.itemId}><img src={row.snapshot.image} alt="" /><div><h3>{row.snapshot.title}</h3><p>{row.buyerId === user.id ? '我买到的' : '我卖出的'} · {date(row.completedAt)} 完成</p><strong>¥{money(row.price)}<span>成交历史价格</span></strong></div></a><div className="trade-confirmations"><span><CheckCircle2 size={14} />买家确认 {date(row.buyerConfirmedAt)}</span><span><CheckCircle2 size={14} />卖家确认 {date(row.sellerConfirmedAt)}</span></div></div></article>) : <Empty title="还没有已完成的交易" description="买卖双方均确认交接后，成交记录会出现在这里。" />}</div></>;
}
function Profile() {
  const { user, run } = useApp();
  const [form, setForm] = useState({ name: user.name, department: user.department, phone: user.phone, wechat: user.wechat });
  return <><PageTitle title="个人资料" /><div className="profile-layout"><form className="panel form-panel" onSubmit={event => { event.preventDefault(); run({ type: 'PROFILE', ...form }, '个人资料已保存'); }}><div className="profile-avatar"><Avatar user={user} size="large" /><div><strong>{user.name}</strong></div></div><div className="form-grid"><label className="field">昵称<input required maxLength={20} value={form.name} onChange={event => setForm({ ...form, name: event.target.value })} /></label><label className="field">院系<input maxLength={40} value={form.department} onChange={event => setForm({ ...form, department: event.target.value })} /></label></div><label className="field">手机号码<input type="tel" maxLength={30} value={form.phone} onChange={event => setForm({ ...form, phone: event.target.value })} placeholder="填写用于联系的手机号" /></label><label className="field">微信号<input maxLength={40} value={form.wechat} onChange={event => setForm({ ...form, wechat: event.target.value })} placeholder="填写用于联系的微信号" /></label><Button>保存资料 <Check size={16} /></Button></form></div></>;
}

function AuthPage({ register = false }) {
  const { run, openDemo } = useApp();
  const [form, setForm] = useState({ username: '', password: '', confirm: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const submit = async event => {
    event.preventDefault(); setError('');
    if (register && form.password.length < 6) { setError('密码至少需要 6 位字符'); return; }
    if (register && form.password !== form.confirm) { setError('两次输入的密码不一致'); return; }
    setBusy(true);
    try {
      const passwordHash = await hashPassword(form.password);
      if (run({ type: register ? 'REGISTER' : 'LOGIN', username: form.username, passwordHash }, register ? '注册成功，欢迎来到南小闲plus' : '欢迎回来')) {
        go(form.username.trim() === 'admin' && !register ? 'admin/review' : 'market');
      }
    } catch { setError('当前浏览器无法完成密码处理，请使用 localhost 或 HTTPS 地址。'); }
    finally { setBusy(false); }
  };
  return <div className="auth-layout"><div className="auth-story"><span className="eyebrow">HELLO, CAMPUS.</span><h1>新的故事，<br />从一次相遇开始。</h1><p>让读完的书继续被翻阅，让喜欢的物品继续被珍惜。<br />欢迎加入校园好物循环计划。</p><img src="/images/books.svg" alt="等待被再次阅读的书籍" /><span><Leaf size={16} />把用过的喜欢，交给需要的同学。</span></div><div className="auth-form"><span className="eyebrow">{register ? 'JOIN THE CIRCLE' : 'WELCOME BACK'}</span><h2>{register ? '成为校园新朋友' : '很高兴，再见到你'}</h2><p>{register ? '普通账号即可同时买卖商品。' : '登录后，继续你的校园好物故事。'}</p><form onSubmit={submit}><label className="field">用户名<input autoComplete="username" required maxLength={20} value={form.username} onChange={event => setForm({ ...form, username: event.target.value })} placeholder="请输入用户名" /></label><label className="field">密码<input type="password" required autoComplete={register ? 'new-password' : 'current-password'} value={form.password} onChange={event => setForm({ ...form, password: event.target.value })} placeholder={register ? '至少 6 位字符' : '请输入密码'} /></label>{register && <label className="field">确认密码<input type="password" required autoComplete="new-password" value={form.confirm} onChange={event => setForm({ ...form, confirm: event.target.value })} placeholder="请再次输入密码" /></label>}{error && <p className="field-error" role="alert">{error}</p>}<Button disabled={busy}>{busy ? '正在处理…' : register ? '注册并开启故事' : '登录'}<ArrowRight size={17} /></Button></form><p className="auth-switch">{register ? '已经有账号？' : '第一次来到这里？'}<a href={register ? '#/login' : '#/register'}>{register ? '去登录' : '注册账号'}</a></p><button className="demo-login" onClick={openDemo}><UsersRound size={16} />使用演示账号体验各角色<ArrowUpRight size={14} /></button></div></div>;
}
function DemoModal({ onClose, onReset }) {
  const { state, run } = useApp();
  return <Modal title="体验不同的校园角色" onClose={onClose}><p className="muted">本地 UI 原型的预设账号，统一密码为 <code>demo123</code>。注册页面仅创建普通用户。</p><div className="demo-accounts">{state.users.filter(row => ['u1', 'u2', 'u3', 'admin'].includes(row.id)).map(account => <button disabled={!account.active} key={account.id} onClick={async () => { if (run({ type: 'LOGIN', username: account.username, passwordHash: await hashPassword('demo123') }, '已登录为' + account.name)) { onClose(); go(account.role === 'admin' ? 'admin/review' : 'market'); } }}><Avatar user={account} /><div><strong>{account.name}<small>{account.role === 'admin' ? '授权管理员' : '普通用户 · 可买可卖'}</small></strong><span>{account.username}{!account.active && ' · 已停用'}</span></div><ArrowRight size={17} /></button>)}</div><div className="demo-reset"><span>重置仅清除本浏览器的原型演示记录。</span><Button variant="secondary" onClick={onReset}>恢复初始演示数据</Button></div></Modal>;
}

function AdminPage({ section }) {
  const titles = { review: ['商品审核', '认真把关，让校园里的每一次交换更放心。'], items: ['商品管理', '查看全部商品状态，及时处理违规信息。'], users: ['用户管理', '维护校园交易秩序，保护正常用户体验。'], logs: ['操作日志', '每一次关键操作，都留下清晰的记录。'], stats: ['业务统计', '看看校园里的好物，正在如何流转。'] };
  const [title, description] = titles[section] || titles.review;
  return <><PageTitle eyebrow="CAMPUS ADMINISTRATION" title={title} description={description} />{section === 'review' ? <AdminReviews /> : section === 'items' ? <AdminItems /> : section === 'users' ? <AdminUsers /> : section === 'logs' ? <AdminLogs /> : section === 'stats' ? <AdminStats /> : <AdminReviews />}</>;
}
function AdminReviews() {
  const { state, run, askReason } = useApp();
  const [selected, setSelected] = useState(null);
  const items = state.items.filter(item => item.status === '待审');
  const item = state.items.find(row => row.id === selected && row.status === '待审');
  return <><div className="summary-cards three"><Summary label="待审核商品" value={items.length} Icon={Clock3} /><Summary label="当前在售" value={state.items.filter(row => row.status === '在售').length} Icon={Package} /><Summary label="全部用户" value={state.users.filter(row => row.role === 'user').length} Icon={UsersRound} /></div><div className="panel"><div className="panel-toolbar"><h2>等待你的审核 <small>{items.length}</small></h2><span className="muted">审核通过后自动上架</span></div>{items.length ? items.map(row => <div className="management-item" key={row.id}><img src={row.image} alt="" /><div className="management-info"><strong>{row.title}</strong><span>{state.users.find(account => account.id === row.sellerId)?.name} · {row.category}</span></div><strong className="table-price">¥{money(row.price)}</strong><Badge status={row.status} /><Button variant="secondary" onClick={() => setSelected(row.id)}>查看并审核 <ArrowUpRight size={15} /></Button></div>) : <Empty title="待审列表已经清空" description="所有好物都已得到认真对待。" />}</div>{item && <Modal title="商品审核" wide onClose={() => setSelected(null)}><div className="review-detail"><img src={item.image} alt={item.title} /><div><Badge status={item.status} /><h3>{item.title}</h3><strong className="review-price">¥{money(item.price)}</strong><p>{item.description || '未填写描述'}</p><dl><dt>分类 / 成色</dt><dd>{item.category} / {item.condition}</dd><dt>交接地点</dt><dd>{item.location}</dd></dl></div></div><div className="modal-actions"><Button variant="secondary" onClick={() => { setSelected(null); askReason({ title: '驳回商品审核', description: '请说明需要修改的内容，卖家可以完善后重新提交。', command: { type: 'REVIEW', itemId: item.id, approved: false }, confirm: '驳回并告知原因' }); }}>驳回</Button><Button onClick={() => { if (run({ type: 'REVIEW', itemId: item.id, approved: true }, '审核通过，商品已上架')) setSelected(null); }}><Check size={16} />通过并上架</Button></div></Modal>}</>;
}
function AdminItems() {
  const { state, askReason } = useApp();
  const [status, setStatus] = useState('全部');
  const [keyword, setKeyword] = useState('');
  const items = state.items.filter(item => (status === '全部' || item.status === status) && item.title.includes(keyword));
  return <div className="panel"><div className="panel-toolbar"><div className="small-search"><Search size={16} /><input aria-label="搜索管理商品" placeholder="搜索商品标题" value={keyword} onChange={event => setKeyword(event.target.value)} /></div><select aria-label="筛选全部商品状态" value={status} onChange={event => setStatus(event.target.value)}><option>全部</option>{ITEM_STATES.map(value => <option key={value}>{value}</option>)}</select></div><div className="table-scroll"><table><thead><tr><th>商品</th><th>发布人</th><th>价格</th><th>状态</th><th>操作</th></tr></thead><tbody>{items.map(item => <tr key={item.id}><td><div className="table-product"><img src={item.image || '/images/placeholder.svg'} alt="" /><div><strong>{item.title || '未命名草稿'}</strong><small>{item.category || '尚未分类'}</small></div></div></td><td>{state.users.find(row => row.id === item.sellerId)?.name}</td><td>¥{money(item.price)}</td><td><Badge status={item.status} /></td><td><div className="table-actions"><button className="text-button" onClick={() => go('item/' + item.id)}>查看</button>{!['违规下架', '已售出'].includes(item.status) && <button className="text-button danger-text" onClick={() => askReason({ title: '违规下架商品', description: '下架后将取消该商品所有有效预约，记录处理原因；该状态不可自行恢复。', command: { type: 'VIOLATION', itemId: item.id }, confirm: '确认违规下架', danger: true })}>违规下架</button>}</div></td></tr>)}</tbody></table></div>{!items.length && <Empty title="没有符合条件的商品" />}</div>;
}
function AdminUsers() {
  const { state, run, askReason } = useApp();
  const [keyword, setKeyword] = useState('');
  const [inspecting, setInspecting] = useState(null);
  const [reason, setReason] = useState('');
  const [revealed, setRevealed] = useState(false);
  const rows = state.users.filter(row => (row.username + row.name).includes(keyword));
  const account = state.users.find(row => row.id === inspecting);
  return <><div className="panel"><div className="panel-toolbar"><h2>校园用户 <small>{rows.length}</small></h2><div className="small-search"><Search size={16} /><input aria-label="搜索用户" placeholder="搜索用户名或昵称" value={keyword} onChange={event => setKeyword(event.target.value)} /></div></div><div className="table-scroll"><table><thead><tr><th>用户</th><th>用户名</th><th>角色</th><th>账号状态</th><th>操作</th></tr></thead><tbody>{rows.map(row => <tr key={row.id}><td><div className="table-user"><Avatar user={row} /><strong>{row.name}</strong></div></td><td>{row.username}</td><td>{row.role === 'admin' ? '授权管理员' : '普通用户'}</td><td><span className={'badge ' + (row.active ? 'green' : 'red')}><i />{row.active ? '正常' : '已停用'}</span></td><td><div className="table-actions">{row.role !== 'admin' && <><button className="text-button" onClick={() => { setInspecting(row.id); setRevealed(false); setReason(''); }}>违规核查</button>{row.active && <button className="text-button danger-text" onClick={() => askReason({ title: '停用用户账号', command: { type: 'DISABLE_USER', userId: row.id }, description: '账号停用后无法登录，其未完成预约将被取消，在售或预约中的自有商品将下架。已有成交保留。', confirm: '确认停用', danger: true })}>停用</button>}</>}</div></td></tr>)}</tbody></table></div>{!rows.length && <Empty title="没有匹配的用户" />}</div>{account && <Modal title="违规核查 · 受限资料访问" wide onClose={() => setInspecting(null)}>{!revealed ? <form onSubmit={event => { event.preventDefault(); if (run({ type: 'INSPECT', userId: account.id, reason }, '核查访问已留痕')) setRevealed(true); }}><p className="muted">仅因违规核查查看必要资料。本次访问会写入不可编辑的操作日志，不改变任何交易结果。</p><label className="field">核查依据<textarea required rows={3} value={reason} onChange={event => setReason(event.target.value)} placeholder="说明具体违规线索及资料访问的必要性" /></label><div className="modal-actions"><Button><Eye size={16} />留痕并查看资料</Button></div></form> : <div className="inspection-result"><div className="contact-panel"><strong>{account.name} · 联系方式</strong><p>{account.phone || '未填手机'} / {account.wechat || '未填微信'}</p></div><h3>相关成交记录</h3>{state.trades.filter(row => row.buyerId === account.id || row.sellerId === account.id).map(row => <div className="inspection-trade" key={row.id}><strong>{row.snapshot.title}</strong><span>{row.id} · ¥{money(row.price)} · {date(row.completedAt)}</span></div>)}{!state.trades.some(row => row.buyerId === account.id || row.sellerId === account.id) && <p className="muted">暂无已完成的成交记录。</p>}<p className="inline-notice"><ShieldCheck size={16} />核查仅供了解情况，不提供代确认交接或修改成交结果的入口。</p></div>}</Modal>}</>;
}
function AdminLogs() {
  const { state } = useApp();
  const [filters, setFilters] = useState({ actor: '', type: '', start: '', end: '' });
  const invalid = filters.start && filters.end && filters.start > filters.end;
  const rows = invalid ? [] : state.logs.filter(row => (!filters.actor || row.actorId === filters.actor) && (!filters.type || row.type === filters.type) && (!filters.start || localDay(row.at) >= filters.start) && (!filters.end || localDay(row.at) <= filters.end));
  return <div className="panel"><div className="log-filters"><label className="field">操作人<select value={filters.actor} onChange={event => setFilters({ ...filters, actor: event.target.value })}><option value="">全部操作人</option><option value="system">系统</option>{state.users.map(row => <option value={row.id} key={row.id}>{row.name}</option>)}</select></label><label className="field">操作类型<select value={filters.type} onChange={event => setFilters({ ...filters, type: event.target.value })}><option value="">全部类型</option>{[...new Set(state.logs.map(row => row.type))].map(type => <option key={type}>{type}</option>)}</select></label><label className="field">开始日期<input type="date" value={filters.start} onChange={event => setFilters({ ...filters, start: event.target.value })} /></label><label className="field">结束日期<input type="date" value={filters.end} onChange={event => setFilters({ ...filters, end: event.target.value })} /></label></div>{invalid && <p className="field-error padded">开始日期不能晚于结束日期。</p>}<div className="table-scroll"><table><thead><tr><th>操作时间</th><th>操作人</th><th>类型</th><th>目标记录</th><th>操作详情</th><th>结果</th></tr></thead><tbody>{rows.map(row => <tr key={row.id}><td className="nowrap">{date(row.at)}</td><td>{row.actorId === 'system' ? '系统' : state.users.find(user => user.id === row.actorId)?.name}</td><td><span className="log-type">{row.type}</span></td><td><code>{row.targetId}</code></td><td className="log-detail">{row.detail}</td><td><span className={'success-text ' + (row.result === '失败' ? 'danger-text' : '')}>{row.result}</span></td></tr>)}</tbody></table></div>{!rows.length && <Empty title="暂无匹配的日志" />}<div className="panel-footnote"><ShieldCheck size={15} />日志只读，不提供修改和删除操作。</div></div>;
}
function AdminStats() {
  const { state } = useApp();
  const today = localDay(Date.now());
  const [range, setRange] = useState({ start: localDay(Date.now() - DAY * 30), end: today });
  const invalid = range.start > range.end;
  const trades = invalid ? [] : state.trades.filter(row => localDay(row.completedAt) >= range.start && localDay(row.completedAt) <= range.end);
  const counts = CATEGORIES.map(category => ({ category, count: state.items.filter(item => item.category === category && item.status === '在售').length }));
  const total = counts.reduce((sum, row) => sum + row.count, 0);
  return <><div className="summary-cards three"><Summary label="当前在售商品" value={total} Icon={Package} suffix="件" /><Summary label="区间已完成成交" value={trades.length} Icon={CheckCircle2} suffix="笔" /><Summary label="校园普通用户" value={state.users.filter(row => row.role === 'user' && row.active).length} Icon={UsersRound} suffix="人" /></div><div className="stats-grid"><div className="panel stats-panel"><h2>各分类当前在售数量</h2><p className="muted">仅统计此刻处于“在售”状态的商品。</p><div className="bar-chart">{counts.map((row, index) => <div className="bar-row" key={row.category}><span>{row.category}</span><div className="bar-track"><i style={{ width: (row.count / Math.max(1, ...counts.map(c => c.count))) * 100 + '%', background: ['#315b48', '#63816a', '#8ca38a', '#abb8a0', '#c4ceb6'][index] }} /></div><strong>{row.count}</strong></div>)}</div></div><div className="panel stats-panel"><h2>成交记录统计</h2><p className="muted">按双方均确认交接的完成日期统计，包含起止日期。</p><div className="form-grid"><label className="field">开始日期<input type="date" required value={range.start} onChange={event => setRange({ ...range, start: event.target.value })} /></label><label className="field">结束日期<input type="date" required value={range.end} onChange={event => setRange({ ...range, end: event.target.value })} /></label></div>{invalid || !range.start || !range.end ? <p className="field-error">请选择有效日期区间，开始日期不能晚于结束日期。</p> : <div className="completed-stat"><CheckCircle2 size={25} strokeWidth={1.4} /><strong>{trades.length}<span>笔</span></strong><p>好物已经遇见下一位主人</p></div>}</div></div><div className="inline-notice stats-notice"><Info size={17} />预约中、单方确认、取消、拒绝和超时均不计为已完成成交。</div></>;
}
