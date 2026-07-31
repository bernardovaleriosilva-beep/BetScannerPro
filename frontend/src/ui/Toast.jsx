import { useEffect, useState } from "react";

function obterIcone(tipo) {
  const icones = {
    success: "✓",
    warning: "!",
    danger: "×",
    info: "i",
  };

  return icones[tipo] ?? icones.info;
}

export default function Toast({
  notification,
  onClose,
}) {
  const [visivel, setVisivel] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setVisivel(true);
    }, 10);

    return () => {
      window.clearTimeout(timer);
    };
  }, []);

  function fechar() {
    setVisivel(false);

    window.setTimeout(() => {
      onClose(notification.id);
    }, 200);
  }

  return (
    <article
      className={[
        "toast",
        `toast--${notification.type ?? "info"}`,
        visivel ? "toast--visible" : "",
      ]
        .filter(Boolean)
        .join(" ")}
      role="status"
      aria-live="polite"
    >
      <div className="toast__icon" aria-hidden="true">
        {obterIcone(notification.type)}
      </div>

      <div className="toast__content">
        <strong>{notification.title}</strong>

        {notification.message && (
          <p>{notification.message}</p>
        )}
      </div>

      <button
        type="button"
        className="toast__close"
        onClick={fechar}
        aria-label="Fechar notificação"
      >
        ×
      </button>
    </article>
  );
}