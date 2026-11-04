import { useSession } from './app/useSession.js';
import { AlertCircle, CheckCircle2, X } from 'lucide-react';
import React, { useState } from 'react';
import { AppContext } from './app/context.js';
import { go, useRoute } from './app/router.js';
import { Button, Empty } from './components/common.jsx';
import { DemoModal } from './components/DemoModal.jsx';
import { ReasonModal } from './components/ReasonModal.jsx';
import { Header } from './layout/Header.jsx';
import { Workbench } from './layout/Workbench.jsx';
import { AdminPage } from './pages/admin/AdminPage.jsx';
import { AuthPage } from './pages/AuthPage.jsx';
import { ItemDetail } from './pages/ItemDetail.jsx';
import { Marketplace } from './pages/Marketplace.jsx';
import { MyItems } from './pages/MyItems.jsx';
import { Profile } from './pages/Profile.jsx';
import { PublishPage } from './pages/PublishPage.jsx';
import { Reservations } from './pages/Reservations.jsx';
import { Trades } from './pages/Trades.jsx';

export default function App() {
  const { state, ready, busy, revision, run, refresh, notice, setNotice } = useSession();
  const [reasonConfig, setReasonConfig] = useState(null);
  const [showDemo, setShowDemo] = useState(false);
  const user = state.user;
  const route = useRoute(user);
  const context = {
    state,
    user,
    run,
    route,
    busy,
    revision,
    notify: (message) => setNotice({ message, error: false }),
    askReason: (config) =>
      setReasonConfig({
        ...config,
        command: {
          ...config.command,
          version:
            config.command.version ??
            state.items.find((row) => row.id === config.command.itemId)?.version,
        },
      }),
    openDemo: () => setShowDemo(true),
  };
  if (!ready)
    return (
      <div className="empty" role="status">
        <h2>正在连接服务…</h2>
        <p>{notice?.message || '正在读取最新数据'}</p>
        <button
          onClick={() =>
            refresh().catch((error) => setNotice({ message: error.message, error: true }))
          }
        >
          重新连接
        </button>
      </div>
    );
  const isPublic =
    route === 'market' || route.startsWith('item/') || route === 'login' || route === 'register';
  const adminRoute = route.startsWith('admin');
  let page;
  if (route === 'market') page = <Marketplace />;
  else if (route.startsWith('item/')) page = <ItemDetail itemId={route.split('/')[1]} />;
  else if (route === 'login' || route === 'register' || (!user && !isPublic))
    page = <AuthPage register={route === 'register'} />;
  else if (adminRoute && user?.role !== 'admin')
    page = (
      <Empty
        title="这是管理员工作台"
        description="请使用已授权的管理员账号登录。"
        action={<Button onClick={() => go('login')}>登录</Button>}
      />
    );
  else if (adminRoute)
    page = (
      <Workbench admin>
        {route.startsWith('admin/items/') ? (
          <ItemDetail itemId={route.split('/')[2]} />
        ) : (
          <AdminPage section={route.split('/')[1] || 'review'} />
        )}
      </Workbench>
    );
  else if (route === 'publish' || route.startsWith('edit/'))
    page = (
      <Workbench>
        <PublishPage key={route} itemId={route.split('/')[1]} />
      </Workbench>
    );
  else if (route === 'mine')
    page = (
      <Workbench>
        <MyItems />
      </Workbench>
    );
  else if (route === 'reservations')
    page = (
      <Workbench>
        <Reservations />
      </Workbench>
    );
  else if (route === 'trades')
    page = (
      <Workbench>
        <Trades />
      </Workbench>
    );
  else if (route === 'profile')
    page = (
      <Workbench>
        <Profile />
      </Workbench>
    );
  else
    page = (
      <Empty
        title="页面暂未找到"
        action={<Button onClick={() => go('market')}>回到逛一逛</Button>}
      />
    );
  return (
    <AppContext.Provider value={context}>
      <Header />
      <main
        key={(user?.id || 'guest') + route}
        aria-busy={busy}
        className={route === 'market' ? 'market-main' : 'app-main'}
      >
        {page}
      </main>
      {notice && (
        <div
          role={notice.error ? 'alert' : 'status'}
          className={'toast ' + (notice.error ? 'error' : '')}
        >
          {notice.error ? <AlertCircle size={19} /> : <CheckCircle2 size={19} />}
          {notice.message}
          <button aria-label="关闭提示" onClick={() => setNotice(null)}>
            <X size={16} />
          </button>
        </div>
      )}
      {reasonConfig && <ReasonModal config={reasonConfig} onClose={() => setReasonConfig(null)} />}
      {showDemo && state.demo && <DemoModal onClose={() => setShowDemo(false)} />}
    </AppContext.Provider>
  );
}
