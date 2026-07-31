# 🚀 BetScanner Pro

Sistema profissional para monitoramento de odds esportivas, identificação de Surebets e análise estatística em tempo real.

---

## ✨ Funcionalidades

- 📊 Dashboard moderno
- ⭐ Identificação automática de Surebets
- 📈 Analytics
- ⚡ Atualização periódica
- 📋 Lista de jogos
- 📡 Status do sistema
- 🕒 Atividade recente
- 💾 Persistência em banco de dados

---

## 🛠 Tecnologias

### Backend

- FastAPI
- SQLAlchemy
- SQLite
- Alembic

### Frontend

- React
- Vite
- Recharts

---

## ▶️ Executando o Backend

```bash
python -m uvicorn main:app --reload
```

A API ficará disponível em:

```
http://127.0.0.1:8000
```

---

## ▶️ Executando o Frontend

```bash
cd frontend
npm install
npm run dev
```

O Dashboard ficará disponível em:

```
http://127.0.0.1:5173
```

---

## 📁 Estrutura

```
BetScannerPro/
│
├── app/
├── database/
├── frontend/
├── migrations/
├── README.md
└── main.py
```

---

## 📌 Roadmap

- ✅ Dashboard
- ✅ Surebets
- ✅ Analytics
- 🔄 Gráficos Avançados
- 🔄 WebSocket
- 🔄 Alertas
- 🔄 Inteligência

---

## 📄 Licença

Projeto desenvolvido para fins de estudo e evolução contínua.