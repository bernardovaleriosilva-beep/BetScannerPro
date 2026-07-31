import { useNotification } from "../context/NotificationContext";
import Toast from "./Toast";

export default function ToastContainer() {
  const {
    notifications,
    removeNotification,
  } = useNotification();

  return (
    <div
      className="toast-container"
      aria-label="Notificações"
    >
      {notifications.map((notification) => (
        <Toast
          key={notification.id}
          notification={notification}
          onClose={removeNotification}
        />
      ))}
    </div>
  );
}