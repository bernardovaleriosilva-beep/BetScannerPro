import {
  createContext,
  useContext,
  useMemo,
  useState,
} from "react";

const SystemStatusContext = createContext(null);

export function SystemStatusProvider({ children }) {
  const [status, setStatus] = useState({
    api: true,
    scanner: true,
    websocket: false,
    banco: true,
    frontend: true,
  });

  const value = useMemo(
    () => ({
      status,
      setStatus,
    }),
    [status],
  );

  return (
    <SystemStatusContext.Provider value={value}>
      {children}
    </SystemStatusContext.Provider>
  );
}

export function useSystemStatus() {
  const context = useContext(SystemStatusContext);

  if (!context) {
    throw new Error(
      "useSystemStatus deve ser usado dentro do SystemStatusProvider",
    );
  }

  return context;
}