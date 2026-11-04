import { createContext, useContext } from 'react';

// App 提供全局状态与操作入口，页面和公共组件通过 useApp() 读取。
export const AppContext = createContext(null);

export const useApp = () => useContext(AppContext);
