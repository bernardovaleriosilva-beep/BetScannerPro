export default function ErrorMessage({
  erro,
  onRetry,
}) {
  if (!erro) {
    return null;
  }

  return (
    <div className="erro">
      <div>
        <strong>Erro:</strong> {erro}
      </div>

      <button
        type="button"
        onClick={onRetry}
      >
        Tentar novamente
      </button>
    </div>
  );
}