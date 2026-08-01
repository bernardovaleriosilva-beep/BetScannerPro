import "./Drawer.css";

export default function Drawer({
  open,
  title,
  onClose,
  children,
}) {
  if (!open) {
    return null;
  }

  return (
    <>
      <div
        className="drawer-backdrop"
        onClick={onClose}
      />

      <aside className="drawer">
        <header className="drawer-header">
          <h2>{title}</h2>

          <button
            type="button"
            onClick={onClose}
            className="drawer-close"
            aria-label="Fechar"
          >
            ✕
          </button>
        </header>

        <div className="drawer-body">
          {children}
        </div>
      </aside>
    </>
  );
}