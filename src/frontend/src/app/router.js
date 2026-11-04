import { useEffect, useState } from 'react';

export const go = (path) => {
  window.location.hash = '/' + path;
  window.scrollTo({ top: 0, behavior: 'instant' });
};

export function resolveRoute(route, user) {
  // All administrator accounts stay in the console, including restored sessions and old links.
  return user?.role === 'admin' && !route.startsWith('admin/') ? 'admin/review' : route;
}

export function useRoute(user) {
  const [requestedRoute, setRoute] = useState(window.location.hash.slice(2) || 'market');
  const route = resolveRoute(requestedRoute, user);
  useEffect(() => {
    if (route !== requestedRoute) {
      window.history.replaceState(null, '', '#/' + route);
      setRoute(route);
    }
  }, [route, requestedRoute]);
  useEffect(() => {
    const handler = () => setRoute(window.location.hash.slice(2) || 'market');
    window.addEventListener('hashchange', handler);
    return () => window.removeEventListener('hashchange', handler);
  }, []);
  return route;
}
