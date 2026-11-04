import { useEffect, useState } from 'react';
import { useApp } from '../app/context.js';
import { request } from './client.js';

// 参数、身份或服务器数据变化时重新查询，并取消过期请求。
export function useResource(path) {
  const { revision, user } = useApp();
  const key = path + ':' + (user?.id || 'guest');
  const [result, setResult] = useState({ key: '', data: null, error: '' });
  useEffect(() => {
    const controller = new AbortController();
    if (path) {
      request(path, { signal: controller.signal })
        .then((data) => setResult({ key, data, error: '' }))
        .catch((error) => {
          if (error.name !== 'AbortError') setResult({ key, data: null, error: error.message });
        });
    }
    return () => controller.abort();
  }, [key, revision]);
  return result.key === key ? result : { data: null, error: '' };
}
