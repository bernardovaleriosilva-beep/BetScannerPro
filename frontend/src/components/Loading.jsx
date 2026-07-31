export default function Loading({
  texto = "Carregando dados...",
}) {
  return (
    <div className="mensagem">
      {texto}
    </div>
  );
}