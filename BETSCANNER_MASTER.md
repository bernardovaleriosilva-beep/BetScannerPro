BetScanner Pro — Documentação Master

1. Visão geral

O BetScanner Pro é uma plataforma para monitoramento de odds esportivas, identificação de surebets, análise de quase surebets e geração de alertas inteligentes.

O sistema utiliza uma arquitetura modular baseada em:

FastAPI

Python

PostgreSQL

SQLAlchemy

Docker Compose

The Odds API

Motores heurísticos

Machine Learning preparado para treinamento

Scheduler

Watchlist

Anti-spam

Dispatcher de alertas

2. Objetivo principal

O objetivo do BetScanner Pro é:

Buscar jogos e odds.

Encontrar as melhores odds por resultado.

Detectar surebets.

Detectar oportunidades próximas de virar surebet.

Avaliar risco, tendência, volatilidade e consenso.

Gerar recomendação operacional.

Monitorar oportunidades continuamente.

Promover automaticamente uma Near Surebet quando ela virar Surebet.

Gerar alertas.

Evitar alertas duplicados.

Disponibilizar alertas para dashboard e API.

3. Estrutura principal do projeto

BetScannerPro/
│
├── main.py
├── docker-compose.yml
├── requirements.txt
├── .env
├── BETSCANNER_MASTER.md
│
├── app/
│   ├── api/
│   │   ├── api.py
│   │   ├── dashboard.py
│   │   ├── intelligence.py
│   │   ├── jogos.py
│   │   ├── odds.py
│   │   ├── surebets.py
│   │   └── __init__.py
│   │
│   ├── intelligence/
│   │   ├── ai_cache.py
│   │   ├── alert_deduplicator.py
│   │   ├── alert_dispatcher.py
│   │   ├── alert_engine.py
│   │   ├── batch_orchestrator.py
│   │   ├── orchestrator.py
│   │   ├── scheduler.py
│   │   │
│   │   ├── engines/
│   │   │   ├── consensus_engine.py
│   │   │   ├── decision_engine.py
│   │   │   ├── decision_models.py
│   │   │   ├── decision_rules.py
│   │   │   ├── near_models.py
│   │   │   ├── near_rules.py
│   │   │   ├── near_surebet_engine.py
│   │   │   ├── opportunity_engine.py
│   │   │   ├── prediction_engine.py
│   │   │   ├── prediction_models.py
│   │   │   ├── prediction_rules.py
│   │   │   ├── recommendation_engine.py
│   │   │   ├── risk_engine.py
│   │   │   ├── similarity_engine.py
│   │   │   ├── trend_engine.py
│   │   │   └── volatility_engine.py
│   │   │
│   │   ├── lifecycle/
│   │   │   └── opportunity_lifecycle.py
│   │   │
│   │   ├── promotion/
│   │   │   └── auto_promotion_engine.py
│   │   │
│   │   ├── similarity/
│   │   │   ├── distance.py
│   │   │   ├── feature_vector.py
│   │   │   ├── ranking.py
│   │   │   └── similarity_index.py
│   │   │
│   │   └── watchlist/
│   │       ├── watchlist_engine.py
│   │       ├── watchlist_models.py
│   │       ├── watchlist_statistics.py
│   │       ├── watchlist_storage.py
│   │       └── monitor/
│   │           └── watchlist_monitor.py
│   │
│   ├── ml/
│   │   ├── auto_labeler.py
│   │   ├── auto_trainer.py
│   │   ├── dataset_builder.py
│   │   ├── feature_engineering.py
│   │   ├── feature_store.py
│   │   ├── model_manager.py
│   │   ├── predictor.py
│   │   ├── sample_registry.py
│   │   ├── trainer.py
│   │   └── models/
│   │       ├── survival_model.py
│   │       └── __init__.py
│   │
│   ├── models/
│   ├── providers/
│   ├── runner/
│   ├── scanner/
│   ├── services/
│   └── utils/
│
├── database/
├── migrations/
└── data/
    └── ml/
        └── models/

4. Fluxo geral do sistema

The Odds API
    ↓
Scanner de jogos e odds
    ↓
Melhores odds por resultado
    ↓
Surebet Detector
    ├── encontrou surebet
    │       ↓
    │   Intelligence Orchestrator
    │       ↓
    │   Prediction / Risk / Trend / Volatility / Consensus
    │       ↓
    │   Decision Engine
    │       ↓
    │   Recommendation Engine
    │       ↓
    │   Alert Engine
    │       ↓
    │   Anti-spam
    │       ↓
    │   Dispatcher
    │       ↓
    │   Dashboard
    │
    └── não encontrou surebet
            ↓
        Near Surebet Engine
            ↓
        Watchlist Engine
            ↓
        Watchlist Monitor
            ↓
        Virou Surebet?
            ↓
        Auto Promotion Engine
            ↓
        Anti-spam
            ↓
        Dispatcher
            ↓
        Dashboard

5. Scanner

Arquivos principais

app/scanner/api_client.py
app/scanner/calculator.py
app/scanner/formatter.py
app/scanner/odds_scanner.py

Responsabilidades

Buscar dados da API.

Formatar jogos.

Encontrar melhores odds.

Calcular soma das probabilidades.

Calcular lucro percentual.

Detectar surebets.

Fórmula da surebet

soma = 1 / odd_1 + 1 / odd_2 + 1 / odd_3

Quando:

soma < 1

existe uma arbitragem matemática.

Lucro teórico

lucro = (1 / soma - 1) × 100

6. Near Surebet Engine

Arquivos

app/intelligence/engines/near_rules.py
app/intelligence/engines/near_models.py
app/intelligence/engines/near_surebet_engine.py

Classificações

Soma das probabilidades

Classificação

menor que 1.000

SUREBET

1.000 até 1.003

QUASE_PRONTA

1.003 até 1.008

MUITO_PROXIMA

1.008 até 1.015

PROXIMA

1.015 até 1.030

OBSERVAR

acima de 1.030

IGNORAR

Exemplo real validado

Botafogo x Fluminense
Soma: 1.007633
Classificação: MUITO_PROXIMA
Near Score: 87.59
Prioridade: ALTA
Monitorar: True

Resultado do teste real

20 jogos recebidos.

9 oportunidades monitoráveis.

1 oportunidade classificada como MUITO_PROXIMA.

8 oportunidades classificadas como OBSERVAR.

7. Intelligence Engines

Opportunity Engine

Avalia a qualidade matemática e financeira da oportunidade.

Risk Engine

Calcula risco operacional e risco de desaparecimento.

Volatility Engine

Avalia estabilidade e variação das odds.

Consensus Engine

Mede alinhamento entre as casas.

Trend Engine

Analisa tendência de subida, queda ou estabilidade.

Similarity Engine

Compara a oportunidade com casos históricos.

Prediction Engine

Consolida sinais de todos os motores e estima:

probabilidade de sobrevivência;

probabilidade de desaparecimento;

probabilidade de melhoria;

lucro esperado;

tempo estimado de vida;

score de previsão;

confiança.

Decision Engine

Converte as análises em uma decisão:

ENTRAR_AGORA
OBSERVAR
AGUARDAR
DESCARTAR

Recommendation Engine

Transforma a decisão técnica em uma recomendação operacional.

8. Batch Orchestrator

Arquivo

app/intelligence/batch_orchestrator.py

Responsabilidades

Processar múltiplas oportunidades.

Trabalhar em paralelo.

Usar cache.

Ordenar resultados.

Consolidar estatísticas.

Isolar erros por item.

Exemplo de métricas

total_processed
total_success
total_errors
average_score
average_survival_probability
average_expected_profit_percent
cache_hits
cache_misses

9. AI Cache

Arquivo

app/intelligence/ai_cache.py

Responsabilidades

Evitar reprocessamento desnecessário.

Gerar chave por conteúdo.

Aplicar TTL.

Registrar hits, misses e evictions.

10. Scheduler

Arquivo

app/intelligence/scheduler.py

Versão validada

1.3.0

Fluxo

Scheduler
→ Batch Orchestrator
→ Alert Engine
→ Anti-spam
→ Dispatcher
→ Dashboard

Estatísticas

ciclos iniciados;

ciclos concluídos;

itens processados;

alertas brutos;

alertas liberados;

alertas bloqueados;

alertas enviados;

falhas de dispatch.

11. Alert Engine

Arquivo

app/intelligence/alert_engine.py

Responsabilidades

Avaliar oportunidades.

Gerar alertas.

Definir nível.

Definir prioridade.

Definir canais.

Produzir título, mensagem e motivos.

Níveis

CRITICO
ALTO
MODERADO
BAIXO
INFORMATIVO

12. Anti-spam

Arquivo

app/intelligence/alert_deduplicator.py

Responsabilidades

Bloquear alertas duplicados.

Aplicar cooldown.

Liberar quando houver mudança relevante.

Liberar quando score subir.

Liberar quando decisão melhorar.

Liberar quando prioridade subir.

Teste validado

Primeiro alerta:

LIBERADO

Segundo alerta idêntico:

BLOQUEADO

Alerta com score maior:

LIBERADO

13. Alert Dispatcher

Arquivo

app/intelligence/alert_dispatcher.py

Canal atual

dashboard

Responsabilidades

Receber alertas liberados.

Enviar para canais configurados.

Registrar histórico.

Armazenar alertas do dashboard.

Contabilizar envios e falhas.

14. Watchlist

Arquivos

app/intelligence/watchlist/watchlist_models.py
app/intelligence/watchlist/watchlist_storage.py
app/intelligence/watchlist/watchlist_statistics.py
app/intelligence/watchlist/watchlist_engine.py
app/intelligence/watchlist/monitor/watchlist_monitor.py

Responsabilidades

Armazenar Near Surebets.

Atualizar scores.

Atualizar classificações.

Detectar melhora e piora.

Detectar mudança de prioridade.

Detectar conversão para Surebet.

Manter histórico.

Eventos

ITEM_CRIADO
ITEM_ADICIONADO
ITEM_ATUALIZADO
SCORE_MELHOROU
SCORE_PIOROU
CLASSIFICACAO_MELHOROU
CLASSIFICACAO_PIOROU
PRIORIDADE_SUBIU
PRIORIDADE_CAIU
VIROU_SUREBET
DEIXOU_SUREBET

Teste validado

OBSERVAR
Near Score 60
↓
SUREBET
Near Score 100

Eventos gerados:

SCORE_MELHOROU
CLASSIFICACAO_MELHOROU
VIROU_SUREBET
PRIORIDADE_SUBIU

15. Watchlist Monitor

Arquivo

app/intelligence/watchlist/monitor/watchlist_monitor.py

Responsabilidades

Buscar jogos atualizados.

Localizar itens ativos.

Reexecutar o Near Surebet Engine.

Atualizar a Watchlist.

Detectar conversões.

Consolidar estatísticas.

Teste validado

total_active_items: 1
total_games_received: 1
total_processed: 1
total_converted_to_surebet: 1
total_errors: 0

16. Auto Promotion Engine

Arquivo

app/intelligence/promotion/auto_promotion_engine.py

Responsabilidades

Receber conversões do Watchlist Monitor.

Detectar evento VIROU_SUREBET.

Montar alerta crítico.

Passar pelo anti-spam.

Enviar ao Dispatcher.

Publicar no dashboard.

Teste validado

Primeira execução:

promoted: 1
alerts_generated: 1
alerts_released: 1
alerts_dispatched: 1
channel_sends: 1

Segunda execução:

alerts_released: 0
alerts_blocked: 1
alerts_dispatched: 0

17. Opportunity Lifecycle Engine

Arquivo

app/intelligence/lifecycle/opportunity_lifecycle.py

Estados

DESCOBERTA
OBSERVAR
MUITO_PROXIMA
QUASE_PRONTA
SUREBET
EXECUTADA
EXPIRADA
DESCARTADA

Eventos

CRIADA
ESTADO_ATUALIZADO
NEAR_SCORE_SUBIU
NEAR_SCORE_CAIU
CLASSIFICACAO_MELHOROU
CLASSIFICACAO_PIOROU
VIROU_SUREBET
ALERTA_ENVIADO
EXECUTADA
EXPIRADA
DESCARTADA

Objetivos

Registrar toda a vida da oportunidade.

Medir tempo até conversão.

Medir tempo total.

Registrar execução.

Registrar expiração.

Criar base para Machine Learning.

18. Machine Learning

Pasta

app/ml/

Modelo atual

RandomForestClassifier

Arquivo principal

app/ml/models/survival_model.py

Estado atual

A estrutura está pronta, mas o modelo ainda depende de mais dados das duas classes:

sobreviveu = True
sobreviveu = False

Componentes

Dataset Builder

Feature Store

Feature Engineering

Sample Registry

Auto Labeler

Trainer

Auto Trainer

Model Manager

Predictor

19. Banco de dados

Banco atual

PostgreSQL 17

Porta

5432

Modelos principais

Jogo
Odd
HistoricoOdd
Surebet
Alerta
Bookmaker
BookmakerFonte

Migrações

Gerenciadas com Alembic.

20. Docker

Serviços

backend
postgres

Mapeamento atual

backend:
Windows 8001 → container 8000

postgres:
Windows 5432 → container 5432

Comandos importantes

Subir:

docker compose up -d

Recriar:

docker compose up -d --build

Reiniciar backend:

docker compose restart backend

Ver status:

docker compose ps

Ver logs:

docker compose logs backend --tail=100

21. API

Base local

http://localhost:8001

Documentação Swagger

http://localhost:8001/docs

Rotas principais

GET  /
GET  /health
GET  /api/jogos
GET  /api/surebets
GET  /api/dashboard

Rotas de IA

GET    /api/ai/scheduler/status
POST   /api/ai/scheduler/start
POST   /api/ai/scheduler/stop
POST   /api/ai/scheduler/run

GET    /api/ai/alerts
GET    /api/ai/alerts/raw
GET    /api/ai/alerts/dashboard
DELETE /api/ai/alerts/dashboard

GET    /api/ai/alerts/antispam
DELETE /api/ai/alerts/antispam

GET    /api/ai/dispatcher/status

22. Configuração do main.py

O arquivo principal deve incluir:

from app.api.intelligence import (
    router as intelligence_router,
)

E depois:

app.include_router(
    intelligence_router,
)

23. Testes de sintaxe

Para validar um arquivo:

docker compose exec backend `
  python -m py_compile caminho/do/arquivo.py

Exemplo:

docker compose exec backend `
  python -m py_compile app/intelligence/scheduler.py

24. Checkpoint atual

Estado atual validado:

Scanner funcionando.

API de jogos funcionando.

Odds chegando.

Surebet Detector funcionando.

Near Surebet Engine funcionando.

Prediction Engine funcionando.

Decision Engine funcionando.

Recommendation Engine funcionando.

Scheduler funcionando.

Batch Orchestrator funcionando.

Alert Engine funcionando.

Anti-spam funcionando.

Dispatcher funcionando.

Watchlist funcionando.

Watchlist Monitor funcionando.

Auto Promotion Engine funcionando.

Lifecycle Engine criado.

Machine Learning preparado.

25. Próximas etapas recomendadas

Integrar o Opportunity Lifecycle ao Watchlist Engine.

Integrar o Lifecycle ao Auto Promotion Engine.

Integrar Watchlist Monitor ao Scheduler principal.

Criar rotas de API da Watchlist.

Criar rotas de API do Lifecycle.

Criar WebSocket para atualizações em tempo real.

Criar painel AI Control Center.

Persistir Watchlist e Lifecycle no PostgreSQL.

Aplicar filtro de casas regulamentadas no Brasil.

Adicionar mercados de escanteios.

Treinar o modelo com dados reais.

Adicionar Telegram, WhatsApp e e-mail.

26. Regras importantes do projeto

Sempre validar sintaxe antes de reiniciar o backend.

Manter módulos desacoplados.

Evitar alterar arquivos já validados sem necessidade.

Criar checkpoint antes de grandes integrações.

Testar sempre com dados simulados antes de usar dados reais.

Confirmar odds diretamente nas casas antes de qualquer ação.

Nenhum motor garante lucro.

Odds podem mudar ou desaparecer rapidamente.

27. Checkpoint Git recomendado

git add .
git commit -m "Checkpoint: Watchlist Monitor, Auto Promotion e Lifecycle"
git push

28. Backup recomendado

Banco:

docker compose exec postgres `
  pg_dump -U postgres betscannerpro `
  > backup_betscanner.sql

Projeto:

BetScannerPro_Checkpoint_2026-08-03.zip

29. Observação final

O BetScanner Pro já possui uma arquitetura robusta de monitoramento e inteligência.

O sistema atualmente consegue:

buscar jogos
→ analisar odds
→ detectar surebets
→ detectar near surebets
→ monitorar oportunidades
→ detectar conversão
→ gerar alerta crítico
→ bloquear duplicados
→ enviar ao dashboard
→ registrar ciclo de vida

Esta documentação deve ser atualizada sempre que um novo módulo, rota ou integração for concluído.