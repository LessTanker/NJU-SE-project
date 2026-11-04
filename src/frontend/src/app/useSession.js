import { useCallback, useEffect, useRef, useState } from 'react';
import { execute, request } from '../api/client.js';

const empty = {
  user: null,
  users: [],
  items: [],
  reservations: [],
  trades: [],
  logs: [],
  demo: false,
};

export function useSession() {
  const [state, setState] = useState(empty);
  const [ready, setReady] = useState(false);
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  const current = useRef(empty);
  const pending = useRef(false);
  const generation = useRef(0);
  const refresh = useCallback(async () => {
    const id = ++generation.current;
    const next = await request('/state');
    if (id === generation.current) {
      current.current = next;
      setState(next);
      setReady(true);
      setRevision((value) => value + 1);
    }
  }, []);
  useEffect(() => {
    const load = () => {
      if (!pending.current)
        refresh().catch((error) => setNotice({ message: error.message, error: true }));
    };
    load();
    const timer = setInterval(load, 15000);
    window.addEventListener('focus', load);
    return () => {
      generation.current++;
      clearInterval(timer);
      window.removeEventListener('focus', load);
    };
  }, [refresh]);
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(null), 7000);
    return () => clearTimeout(timer);
  }, [notice]);
  async function run(command, message) {
    if (pending.current) return false;
    pending.current = true;
    setBusy(true);
    ++generation.current;
    let committed = false;
    try {
      const result = await execute(command, current.current);
      committed = true;
      if (['LOGIN', 'LOGOUT', 'REGISTER'].includes(command.type)) {
        current.current = empty;
        setState(empty);
        setReady(false);
      }
      await refresh();
      if (message) setNotice({ message, error: false });
      return result ?? true;
    } catch (error) {
      if (!committed) await refresh().catch(() => {});
      setNotice({
        message: committed ? '操作已保存，但刷新失败；请重新加载查询最新记录。' : error.message,
        error: true,
      });
      return false;
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  return { state, ready, busy, revision, run, refresh, notice, setNotice };
}
