import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
} from "react";

const NotificationContext = createContext(null);

export function NotificationProvider({ children }) {
  const [notifications, setNotifications] = useState([]);
  const [activity, setActivity] = useState([]);

  const removeNotification = useCallback((id) => {
    setNotifications((current) =>
      current.filter((item) => item.id !== id),
    );
  }, []);

  const addNotification = useCallback(
    (notification) => {
      const id =
        crypto.randomUUID?.() ??
        Date.now().toString();

      const item = {
        id,
        duration: 5000,
        createdAt: new Date().toISOString(),
        ...notification,
      };

      setNotifications((current) => [
        ...current,
        item,
      ]);

      setActivity((current) =>
        [item, ...current].slice(0, 50),
      );

      window.setTimeout(() => {
        removeNotification(id);
      }, item.duration);
    },
    [removeNotification],
  );

  const value = useMemo(
    () => ({
      notifications,
      activity,
      addNotification,
      removeNotification,
    }),
    [
      notifications,
      activity,
      addNotification,
      removeNotification,
    ],
  );

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  );
}

export function useNotification() {
  const context = useContext(NotificationContext);

  if (!context) {
    throw new Error(
      "useNotification deve ser usado dentro do NotificationProvider",
    );
  }

  return context;
}