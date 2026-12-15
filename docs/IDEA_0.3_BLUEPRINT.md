# LIFE QUEST — IDEA 0.3 (Antigravity Joins)
## Game Design Blueprint & Arquitetura do Life Control Panel Self-Hosted

> [!IMPORTANT]
> **Regra de Linhagem:** A **IDEA 0.1** (*The Roguelike Life System*) continua sendo o checkpoint fundamental intacto. A **IDEA 0.2** (*The Living Quest System*) expande a execução dinâmica e a economia de recompensas. A **IDEA 0.3** unifica ambas com os motores de capacidade (*Worker Allocation*), equilíbrio (*Pressure & Recovery*), automação (*Idle Engine*) e a arquitetura técnica de um **Life Control Panel self-hosted em container com integrações externas**.

---

## 1. Visão Unificada e Princípios Invioláveis

**LIFE QUEST** não é uma lista de tarefas com pontos colados por cima — é um **sistema operacional pessoal jogável** que combina a clareza de um painel de controle minimalista com a progressão de *roguelikes*, a gestão de recursos de *board games* (*worker placement*) e a assistência contínua de *idle games*.

| Versão | Papel na Arquitetura | Núcleo Consolidado |
| :--- | :--- | :--- |
| **IDEA 0.1** | Fundação conceitual | Campaign, Runs (Daily/Weekly/Monthly + Seasons), 6 Árvores de Vida, Atributos Globais, XP imutável, Recovery XP, Quest Migration, Boss Quests, Random Events, Safe Mode. |
| **IDEA 0.2** | Execução viva e economia | Objective vs. Routine Quests, Automatic Trigger Engine (Hybrid Availability), Step-based Execution, Quest Timer, Quest ≠ Ocorrência, Economia Híbrida (XP + **Shadow Points** em Vault/Cycle Wallet), Mission Intelligence. |
| **IDEA 0.3** | Controle de capacidade, equilíbrio e plataforma | Worker Allocation Engine, Pressure & Recovery (fórmula + autonomia + seleção), Idle Engine, Integrações prioritárias (Nextcloud Calendar, Home Assistant, Obsidian/Markdown) e Arquitetura Self-Hosted Modular em Docker. |

### As 11 Leis Invioláveis do Sistema
1. **O jogo serve à vida:** jamais criar obrigação de jogar acima de viver.
2. **No XP Loss:** XP é um ledger histórico imutável; nunca é subtraído.
3. **No Skill Decay:** habilidades não regridem por inatividade.
4. **No Punishment:** ciclos incompletos geram diagnóstico e contenção, nunca punição moral.
5. **Recovery is Progression:** retomar após uma pausa concede *Recovery XP*.
6. **Rest is Valid:** descanso e margem para imprevistos são recursos planejáveis de primeira classe.
7. **Human-in-the-Loop Reality:** automações planejam, preparam e alertam, mas **nunca** marcam ações reais como concluídas sem confirmação humana (ou sinal externo explicitamente autorizado).
8. **Single Quest Identity:** uma quest não é duplicada entre Daily, Weekly e Monthly; existe uma identidade única com instâncias/ocorrências.
9. **Planned ≠ Executed:** planejamento e execução real são registros separados para calibrar o sistema com honestidade.
10. **Self-Hosted & Local-First Ownership:** seus dados de vida ficam sob seu controle em PostgreSQL dentro da sua própria infraestrutura em container.
11. **Working First, Modular by Default:** colocar uma build inicial funcional no ar primeiro e evoluir a partir do uso real — com módulos desacoplados, regras configuráveis e *feature flags* para mudar ou remover mecânicas sem dor.

---

## 2. Hierarquia Temporal e Ciclo de Vida das Runs

```
LIFE CAMPAIGN (Trajetória permanente — nunca reseta)
 └── SEASON (90 dias · Tema narrativo e objetivos trimestrais · Opcional)
      └── MONTHLY RUN ("Chapter" · Evolução das árvores, finanças, prioridades)
           └── WEEKLY RUN ("Expedition" · Projetos, metas semanais, capacidade)
                └── DAILY RUN ("Board do Dia" · Execução, timers, hábitos, foco)
                     └── QUEST OCCURRENCE → STEPS → EXECUTION SESSIONS
```

### Fluxo Operacional de um Ciclo (Run Lifecycle)

```mermaid
flowchart LR
    P["1. Preparation\nEscolher quests, alocar workers\ne reservar margem"] --> A["2. Active Run\nExecutar etapas, rodar timers,\nreceber triggers e eventos"]
    A --> E["3. Extraction & Review\nAnalisar realizado vs. planejado\ne migrar pendencias"]
    E --> PR["4. Permanent Progression\nRegistrar XP ledger, evoluir skills,\ndesbloquear milestones e Shadow Points"]
    PR --> N["5. Next Run\nIdle Engine prepara proximo board\ncom aprendizados calibrados"]
    N --> P
    E -.-> M["Quest Migration\nCarry Forward | Backlog |\nSomeday | Reassess | Cancelled"]
    A -.-> R["Pressure & Recovery\nMonitoramento continuo\ne Safe/Critical Mode"]
```

### Regras de Inventário e Quest Migration (Preservadas da 0.1)
* **Inventário Guiado por Capacidade:** referência padrão de `3 Main Quests`, `5 Side Quests`, `3 Optional Quests` por ciclo — ajustado dinamicamente pelo tempo/energia realmente livres no calendário.
* **Quest Migration (5 destinos no Extraction & Review):**
  * `Carry Forward` (leva para o próximo ciclo), `Backlog` (volta à fila inativa), `Someday` (exploração futura), `Reassess` (exige nova decisão), `Cancelled` (encerrada).
  * **Trava Anti-Estagnação:** ao atingir **3 Carry Forwards consecutivos**, o sistema dispara um aviso amigável sugerindo quebrar em etapas menores, reduzir escopo, converter em *Someday* ou cancelar.

---

## 3. Os 6 Motores do LIFE QUEST (Especificação Unificada)

### 3.1 Quest & Trigger Engine (IDEA 0.1 + 0.2)

#### Arquétipos de Missão
| Tipo | Natureza | Mecânica Principal |
| :--- | :--- | :--- |
| **Objective Quest** | Tarefa ou meta com destino claro | Prazo opcional, prioridade, estimativa, progresso por etapas. |
| **Routine Quest** | Atividade recorrente por frequência | Meta em janela temporal (ex.: `3x/semana`), gera **Ocorrências** sob demanda ou via Trigger. |
| **Boss Quest** | Grande projeto ou entrega complexa | Dividida em *Boss Phases* (milestones), agrega sub-quests e desbloqueia recompensas maiores. |
| **Recovery Mission** | Missão de contenção e retomada | Criada ou sugerida sob pressão alta para destravar backlog e reduzir `Pressure`. |
| **Random Event** | Evento inesperado da vida real | Registrado pelo usuário (ou integração): *Unexpected Opportunity*, *Free Time*, *Energy Boost*, *External Obligation*, *New Discovery*. Ajusta capacidade ou gera quest. |

#### Execução por Etapas e Timer (*Step-based Execution*)
* Uma **Quest** tem identidade permanente; cada aparição no tempo é uma **QuestOccurrence**; cada ocorrência pode ter **Steps** independentes; cada trabalho real gera **ExecutionSessions** (início, pausa, fim, duração real).
* **Três desfechos de sessão:** *Completa*, *Parcial* (salva etapa e tempo acumulado) e *Interrompida* (registra tempo gasto sem marcar conclusão).
* **Configuração de XP por missão:** por etapa/sessão (ex.: estudos, projetos) ou apenas na conclusão total (ex.: lavar banheiro).

#### Automatic Trigger Engine (*Hybrid Availability*)
Combina **3 fontes** para escolher janelas elegíveis de *Surprise Missions*:
1. **Calendar-based:** compromissos importados/cadastrados bloqueiam horários.
2. **Behavior-based:** histórico de horários em que você efetivamente conclui missões semelhantes.
3. **Preferences-based:** janelas permitidas, horários silenciosos, teto diário de notificações, intervalo mínimo entre disparos e limite de missões surpresa simultâneas.

Respostas possíveis ao disparo: `Complete` · `Snooze` · `Skip` (sem punição) · `Reschedule`. Ignorar um disparo **nunca** é classificado pelo algoritmo como "improdutividade".

> [!TIP]
> **Decisão Confirmada #5 (Janela de Validade das Surprise Missions — Baseline v0.3):** adotar **Validade Variável por Tipo e Frequência (Opção C)**.
> * Rotinas diárias/frequentes (`>= 3x/semana`): válidas até o fim da janela do dia (ex.: 23:59).
> * Rotinas semanais (`1–2x/semana`): válidas por 48–72h ou até o fim da *Weekly Run*.
> * Tarefas oportunísticas/rápidas (`<= 15 min`): janela configurável de 4–8h, com opção de `Snooze` para o próximo bloco livre.

---

### 3.2 Worker Allocation Engine (Gestão de Capacidade)

Representa sua capacidade real como trabalhadores abstratos alocados no tabuleiro do ciclo:

| Recurso | Unidade no Sistema | Comportamento |
| :--- | :--- | :--- |
| **Time Workers** | Blocos de 30 min (configurável) | Derivados do seu dia útil menos compromissos fixos e **Reserva de Imprevistos (15%–20%)**. |
| **Energy** | Pontos diários adaptativos (ex.: 0–100) | Consumida conforme esforço físico/mental da quest; ajustada pelo check-in diário e histórico. |
| **Focus** | Pontos de concentração por turno | Maior nos turnos de pico pessoal (ex.: manhã), menor em turnos cansados. |
| **Money** | Saldo/orçamento disponível | Conectado a custos reais de quests/projetos e integrações financeiras. |
| **Materials** | Checklist de pré-requisitos | Itens, contextos ou locais necessários (ex.: `@casa`, `@pc`, `material X`) que habilitam a execução. |

**Modos de Alocação:**
1. **Manual Placement:** você arrasta/aloca cada quest no bloco do dia.
2. **Assisted Placement:** o motor sugere o melhor encaixe considerando prazo, `Energy`/`Focus` do turno e duração real aprendida.
3. **Automatic Placement:** preenche automaticamente os slots autorizados respeitando a reserva de imprevistos e travas de prioridade.

> [!TIP]
> **Decisão Confirmada #1 (Especialização dos Trabalhadores — Baseline v0.3):** adotar **Trabalhadores Genéricos com Atributos de Turno no Núcleo (1A)**.
> * Nos MVPs e Fases 1–7, *Time Workers* são blocos neutros qualificados pelos níveis de `Energy` e `Focus` do período em que existem (evita rigidez frustrante no dia a dia).
> * Na **Fase 8 (Advanced Mechanics)**, especializações entram como **upgrades opcionais** da árvore de habilidades (ex.: *Deep Work Specialist* dando +10% bônus de foco em blocos matutinos).

---

### 3.3 Progression Engine (Evolução Permanente)

Separa explicitamente **4 camadas** para evitar inflação artificial de níveis por tarefas triviais:

1. **XP (`XPTransaction` Ledger):** registro append-only com origem, data, tipo (`EXECUTION`, `CONSISTENCY`, `EXPLORATION`, `PROJECT_COMPLETION`, `REFLECTION`, `RECOVERY_XP`) e vínculo à ocorrência.
2. **Skill Progression (`SkillTree` → `SkillNode`):** 6 árvores independentes e personalizáveis (**Personal**, **Professional**, **Hobby**, **Relationship**, **Mental**, **Spiritual**), cada uma com subárvores próprias.
3. **Global Character Attributes:** 6 indicadores não-morais derivados das ações e skills — `Discipline`, `Knowledge`, `Creativity`, `Resilience`, `Organization`, `Social`.
4. **Milestones & Achievements:** marcos permanentes de projetos/estudos (ex.: concluir curso, lançar v1) e conquistas de narrativa (*First Steps*, *Comeback*, *New Expedition*, *Boss Slayer*).

**Referência inicial de XP (configurável):**
* Micro/Pequena (`<= 15m`): `5 XP` · Normal (`15–45m`): `15 XP` · Complexa (`> 45m`): `30 XP` · Sessão de estudo/foco: `20 XP` · Conclusão de projeto: `100 XP` · Milestone / Boss Phase: `150 XP` · **Recovery XP** (retomar atividade pausada há `>= 7 dias`): `+15 XP` bônus.

---

### 3.4 Hybrid Reward Economy (XP vs. Shadow Points)

Duas economias rigorosamente separadas:
* **XP:** nunca é gasto, nunca expira, mede evolução de vida.
* **Shadow Points (`SP`):** moeda oficial de poder de compra para recompensas reais, também registrada em ledger imutável (`RewardTransaction`).

#### Carteiras Híbridas
* **Permanent Vault (Cofre Permanente):** acumula `Shadow Points` para **Long-term Rewards** (viagem, computador, equipamento). Nunca reseta. Pode ser vinculado opcionalmente a uma regra explícita de conversão real (ex.: `10 SP = R\$ 10` transferidos para poupança do objetivo).
* **Cycle Wallet (Carteira do Ciclo):** financia **Short-term** e **Mid-term Rewards** na loja da semana/mês (jantar especial, jogo, noite livre).
* **Split configurável por missão:** ex.: `+20 XP` + `10 SP` (`60% Permanent Vault` / `40% Cycle Wallet`).
* **Regra de Encerramento de Ciclo (sem confisco silencioso):** ao fechar a run, o saldo não utilizado da `Cycle Wallet` oferece escolha explícita: **Resgatar agora**, **Transferir 50%–100% para o Permanent Vault** ou **Rolar com teto para o próximo ciclo**.

---

### 3.5 Pressure & Recovery Engine (Proteção contra Burnout)

O motor monitora sinais de perda de controle em **dois componentes**:
* **Pressure Meter (0–100, temporário):** termômetro operacional do momento atual.
* **Penalty Archive (permanente):** log diagnóstico (não punitivo) de episódios de sobrecarga, causas-raiz e recuperações bem-sucedidas.

#### Faixas do Pressure Meter
| Faixa | Estado | Comportamento do Sistema |
| :--- | :--- | :--- |
| `0–34` | **Calm / Flow** | Operação normal, *Surprise Missions* ativas, bônus de consistência normais. |
| `35–64` | **Elevated** | Alerta visual suave, sugestão de revisão de escopo, redução da frequência de *Surprise Missions*. |
| `65–84` | **High (Safe Mode Sugerido)** | Bloqueia novas *Surprise Missions*, destaca pendências vencidas e oferece botão de ativar *Auto-Focus*. |
| `85–100` | **Critical Mode** | Entra em contenção visual focada em 1 *Main Quest* + *Recovery Missions*. |

> [!TIP]
> **Decisões Confirmadas #2, #3 e #4 (Baseline v0.3 — ajustáveis após testes reais):**
>
> * **#2 — Autonomia do Critical Mode (2A — Semi-automático com 1 clique):** ao atingir `Pressure >= 85`, a interface aplica automaticamente o **filtro visual de contenção** (oculta tarefas opcionais e destaca *Main Quest* + *Recovery Missions*), mas **só adia/replaneja missões no banco após 1 clique de confirmação** (*"Aplicar Plano de Contenção"*).
> * **#3 — Fórmula Exata de Pressure (3A + 3B calibrado, sem perda de XP):**
>   * **Aumentos:** Missão crítica vencida `+15` · Missão normal vencida `+5` · Ciclo fechado sem triagem de pendências `+10` · Overbooking (`tempo planejado > 100% capacidade líquida`) `+10` · Dívida acumulada (`backlog vencido > 40% da semana`) `+15`.
>   * **Reduções:** Concluir *Recovery Mission* `-20` · Triar pendências no *Extraction & Review* `-10` · Concluir etapa de *Main Quest* `-10` · Dia de descanso validado em *Safe Mode* `-15`.
>   * **Impacto real:** nunca remove XP nem `Shadow Points` já conquistados; apenas pausa multiplicadores temporários de bônus e congela *Surprise Missions* até retornar abaixo de `65`.
> * **#4 — Seleção de Recovery Missions (4A — Diagnóstico + Menu de 3 opções):** o motor classifica a causa-raiz em 3 perfis (**Sobrecarga de Planejamento**, **Acúmulo de Micro-pendências**, **Baixa Energia/Execução Travada**) e gera **3 opções concretas** (1 triagem rápida de 15 min, 1 *quick win* real do backlog, 1 micro-passo da *Main Quest* ou ajuste de carga), permitindo escolher 1–2 (com possibilidade de puxar também do catálogo pessoal do usuário).

---

### 3.6 Idle Engine & Mission Intelligence

* **Automação em Background (Idle Engine):** gera novas ocorrências de *Routine Quests*, monitora vencimentos, recalcula *Time Workers* após sincronizações de calendário, detecta conflitos de agenda, prepara o rascunho do próximo *Daily Board* e entrega um **Return Report** ("O que aconteceu enquanto você estava fora") ao abrir o painel.
* **Mission Intelligence (Aprendizado Estatístico Simples):** acompanha `estimativa vs. duração real`, taxa de conclusão por turno e desvios de capacidade. Após `>= 5` execuções, sugere recalibrar estimativas (ex.: *"Lavar louça: estimado 15m → média real 21m. Atualizar?"*).

---

## 4. Camada "Antigravity Joins": Arquitetura Self-Hosted & Integrações

Como o **LIFE QUEST** será sua plataforma **self-hosted em container** atuando como **Life Control Panel** — e precisa permanecer **modular e aberto a mudanças** conforme você descobre o que funciona no uso real —, cada motor e cada integração funcionam como módulos desacoplados que podem ser ativados, ajustados ou trocados sem reescrever o núcleo.

### 4.1 Arquitetura do Sistema e Topologia de Containers

```mermaid
flowchart TB
    subgraph Client["Acesso do Usuario"]
        Browser["Browser Desktop / Mobile\nHTMX + Tailwind + DaisyUI + ECharts"]
        HAUI["Home Assistant Dashboard\nVisualizador de estado: Sala / Quarto / Rotinas"]
    end

    subgraph Host["Docker Compose (Self-Hosted Container Stack)"]
        Caddy["Caddy\nReverse Proxy + TLS"]
        Web["lifequest-web\nDjango Modular Monolith + DRF"]
        Worker["lifequest-worker\nIdle Engine + Trigger Scheduler + Sync"]
        DB[("PostgreSQL\nFonte Oficial + Ledgers")]
        Redis[("Redis / Valkey\nOpcional em fases futuras")]
    end

    subgraph CoreIntegrations["Integracoes Prioritarias (Connectors)"]
        NC["Nextcloud Calendar\nCalDAV (Compromissos -> Time Workers)"]
        HA["Home Assistant\nAPI / Webhooks / Sensores de Estado"]
        Obs["Obsidian / Markdown Vault\nDocumentacao do Sistema + Run Reviews"]
    end

    Browser --> Caddy --> Web
    Web --> DB
    Worker --> DB
    Worker -.-> Redis
    Web -.-> Redis
    CoreIntegrations <--> Worker
    CoreIntegrations <--> Web
    HA --> HAUI
```

### 4.2 Estratégia de Empacotamento Self-Hosted (2 Perfis)
Para manter a operação leve e fácil de evoluir:
* **Perfil `mvp` (Fases 2–4):** apenas **3 containers** (`caddy`, `lifequest-web` + agendador leve usando PostgreSQL, e `postgres`). Pouca RAM, backup em um único `pg_dump` e fácil de subir no seu servidor doméstico.
* **Perfil `full` (Fases 5–8):** adiciona `redis` + `celery` (worker + beat) apenas quando o volume de syncs (Nextcloud/Home Assistant), *Trigger Engine* e *Idle Engine* exigir filas dedicadas.

### 4.3 Integration Layer — Padrão de Conectores Modulares (Hexagonal / Adapter)

Toda integração implementa um contrato único em `apps/integrations`, isolando o domínio de qualquer ferramenta externa:
1. **Inbound Sync / Webhook** → grava um `ExternalEvent` bruto (idempotente por `provider + external_id`).
2. **Mapper / Rule Engine** → traduz sinais externos para o domínio do LIFE QUEST:
   * **Nextcloud Calendar (CalDAV):** eventos/compromissos viram `CalendarBlock`, bloqueando automaticamente `Time Workers` e alimentando a *Hybrid Availability*.
   * **Home Assistant (Inbound):** eventos ou sensores (ex.: chegada em casa, botão/NFC, status de dispositivos) podem habilitar contextos (`@casa`) ou sugerir/confirmar rotinas.
   * **Obsidian / Markdown:** sincronização de arquivos `.md` para manter a documentação viva do sistema (regras, árvores, metas) e capturar notas/ideias sem dependência proprietária.
3. **Outbound Dispatcher & State Publisher** → envia estado do LIFE QUEST para fora:
   * **Home Assistant (Outbound / Visualizador de Estado da Casa):** expõe endpoints/sensores derivados de *Routine Quests* marcadas com `home_zone` (ex.: `sala_limpa`, `quarto_limpo`, `banheiro_limpo`), informando estado atual (`clean` / `due_soon` / `overdue`), data da última conclusão e próximo vencimento — pronto para montar cards e visualizadores no Home Assistant.
   * **Obsidian / Markdown Export:** exporta *Run Reviews*, relatórios de temporada e documentação de arquitetura/regras diretamente em `.md`.

| Integração Prioritária | Direção | Papel no LIFE QUEST | Fase Prevista |
| :--- | :--- | :--- | :--- |
| **Nextcloud Calendar (CalDAV)** | Leitura (e escrita opcional depois) | Bloqueia *Time Workers* reais e alimenta o *Hybrid Availability* do Trigger Engine. | Fase 5 |
| **Obsidian / Markdown Vault** | Leitura & Exportação `.md` | Documentação viva do projeto, registro de *Run Reviews* e organização de conhecimento. | Fase 2 (docs) / Fase 5 (sync) |
| **Home Assistant** | Bidirecional (API / Webhooks / Sensores) | Publica estados de manutenção da casa (*sala limpa*, *quarto limpo*, etc.) para visualizador no HA e envia notificações/gatilhos. | Fase 6 |

---

## 5. Modelo de Dados Consolidado e Módulos Django

### Estrutura do Monólito Modular (`lifequest/`)
* `apps/core` — Usuários, preferências, horários silenciosos, configurações do sistema.
* `apps/campaigns` — `Campaign`, `Season`, `Run` (Daily/Weekly/Monthly), `RunReview`, `MigrationRecord`.
* `apps/quests` — `Quest`, `QuestOccurrence`, `QuestStep`, `ExecutionSession`, `TriggerRule`, `RandomEvent`.
* `apps/allocation` — `CapacityProfile`, `WorkerPool`, `WorkerAllocation`, `CalendarBlock`.
* `apps/progression` — `LifeSegment`, `SkillTree`, `SkillNode`, `XPTransaction`, `AttributeSnapshot`, `Milestone`, `Achievement`.
* `apps/economy` — `RewardWallet` (Vault & Cycle), `RewardTransaction`, `RewardItem`, `RewardRedemption`.
* `apps/recovery` — `PressureSnapshot`, `PenaltyArchiveEntry`, `RecoveryPlan`.
* `apps/idle` — `IdleJobLog`, `ReturnReport`, `MissionMetric` (Mission Intelligence).
* `apps/integrations` — `IntegrationConnection`, `ExternalEvent`, `SyncMapping`, `OutboundWebhook`.

### Diagrama Entidade-Relacionamento (Núcleo Unificado)

```mermaid
erDiagram
    CAMPAIGN ||--o{ SEASON : contains
    CAMPAIGN ||--o{ RUN : has
    CAMPAIGN ||--o{ LIFE_SEGMENT : tracks
    LIFE_SEGMENT ||--o{ SKILL_TREE : organizes
    SKILL_TREE ||--o{ SKILL_NODE : contains

    QUEST ||--o{ QUEST_OCCURRENCE : generates
    QUEST ||--o{ TRIGGER_RULE : defines
    RUN ||--o{ QUEST_OCCURRENCE : schedules
    QUEST_OCCURRENCE ||--o{ QUEST_STEP : breaks_into
    QUEST_OCCURRENCE ||--o{ EXECUTION_SESSION : logs
    QUEST_OCCURRENCE ||--o{ WORKER_ALLOCATION : consumes

    CAMPAIGN ||--o{ XP_TRANSACTION : records
    SKILL_NODE ||--o{ XP_TRANSACTION : receives
    QUEST_OCCURRENCE ||--o{ XP_TRANSACTION : awards

    CAMPAIGN ||--o{ REWARD_WALLET : owns
    REWARD_WALLET ||--o{ REWARD_TRANSACTION : records
    REWARD_ITEM ||--o{ REWARD_TRANSACTION : redeemed_via

    RUN ||--o| RUN_REVIEW : closes_with
    RUN_REVIEW ||--o{ MIGRATION_RECORD : produces
    RUN ||--o{ PRESSURE_SNAPSHOT : monitors
    CAMPAIGN ||--o{ PENALTY_ARCHIVE : logs

    INTEGRATION_CONNECTION ||--o{ EXTERNAL_EVENT : ingests
```

---

## 6. Experiência de Uso (UX) e Identidade Visual

Seguindo a direção consolidada na **IDEA 0.1**: **interface limpa e funcional estilo Control Panel / Notion nas telas operacionais**, com **camada visual RPG/Board Game rica nas telas de progressão, Boss Quests e tabuleiro do ciclo**.

### As 5 Telas Essenciais do MVP
1. **Daily Board (Home):** resumo de hoje (Main/Side/Optional Quests), status da Run, barra discreta de XP e **Shadow Points (`SP`)**, Quick Capture e indicador de *Pressure*.
2. **Quest Runner:** foco em uma missão ativa com checklist de etapas, cronômetro com pausa/retomada e registro de sessão.
3. **Extraction & Review Wizard:** fluxo guiado de 2 minutos no fim da Daily/Weekly Run para celebrar entregas, receber XP / `SP` e migrar pendências (`Carry Forward`, `Backlog`, `Someday`, `Reassess`, `Cancelled`).
4. **Progression & Campaign:** visão das 6 árvores de vida, nível, atributos globais, conquistas e linha do tempo imutável de XP.
5. **Control Panel / Settings:** gerenciamento de recorrências, loja de recompensas (`Shadow Points`), horários silenciosos, *feature flags* modulares e hub de integrações self-hosted.

---

## 7. Roadmap Unificado & Recorte Exato do MVP

> [!IMPORTANT]
> **Estratégia "Funcionar Primeiro, Evoluir pelo Uso":** Como ainda não há histórico real de uso, cada fase entrega um sistema utilizável e modular. Nenhuma regra de jogo será chumbada em código: pesos, limites, módulos ativos e integrações serão configuráveis para adaptar o sistema à prática real.

| Fase | Nome | Foco Principal | Entregável Verificável ("Done") |
| :--- | :--- | :--- | :--- |
| **Fase 1** | **Game Design Blueprint** | Consolidar IDEA 0.3 e fechar baseline | Este documento aprovado como especificação viva. |
| **Fase 2** | **Core Architecture** | Repo Django modular + PostgreSQL + Docker Compose + Auth + Modelos base + Ledgers (`XP` e `Shadow Points`) + docs Markdown sincronizáveis | Container sobe com `docker compose up`, migrations ok, testes unitários do Progression Engine passando. |
| **Fase 3** | **First Playable (Build Inicial / MVP v0.1)** | Quests (Objective + Routine básica), Steps, Quest Timer, Daily & Weekly Runs, XP + `Shadow Points`, Extraction & Review com Quest Migration | **Build inicial rodando no seu container** para uso diário real e coleta de feedback prático. |
| **Fase 4** | **Permanent Progression & Economy** | 6 Árvores de Vida + Skill Nodes + Milestones + Achievements + Hybrid Reward Economy (`Permanent Vault` + `Cycle Wallet` em `Shadow Points`) | Loja de recompensas ativa e evolução visual das 6 árvores. |
| **Fase 5** | **Capacity & Core Integrations v1** | Worker Allocation Engine (`Time`/`Energy`/`Focus`), reserva de imprevistos, **Nextcloud Calendar (CalDAV)** e **Obsidian/Markdown** (documentação + export de reviews) | Tabuleiro respeita compromissos reais do Nextcloud e gera/sincroniza documentação em Markdown. |
| **Fase 6** | **Home Assistant, Pressure & Living Triggers** | **Home Assistant** (webhooks/API + sensores de estado da casa como *sala limpa* / *quarto limpo*), Pressure Meter, Penalty Archive, Auto-Focus, Recovery Missions, Safe Mode e Automatic Trigger Engine (*Surprise Missions*) | Home Assistant exibe o estado das rotinas da casa e o sistema protege contra sobrecarga. |
| **Fase 7** | **Life Expansion & Analytics** | Boss Quests, Seasons (90d), Random Events, gestão de áreas de vida completas e Analytics (ECharts) | Painel completo integrando projetos de longo prazo e estatísticas reais de uso. |
| **Fase 8** | **Idle Engine & Advanced Mechanics** | Return Reports, Mission Intelligence adaptativa, especializações de trabalhadores, automações estilo drones e polish RPG avançado | Experiência completa de Life Control Panel + Roguelike/Idle/Board Game calibrada pelo uso real. |

> [!NOTE]
> **O que fica explicitamente FORA da Build Inicial (Fase 3) para garantir entrega rápida:**
> Worker placement automático, Surprise Missions adaptativas, visualizador do Home Assistant, árvores complexas com dezenas de nós, drones/idle avançado e integrações secundárias. Tudo tem lugar reservado na arquitetura modular, mas não atrasa o primeiro uso real.

---

## 8. Baseline Aprovado — Decisões Fechadas na IDEA 0.3

| # | Tema | Decisão Aprovada (Baseline v0.3) | Status |
| :--- | :--- | :--- | :--- |
| **1** | Especialização de trabalhadores | Genéricos com atributos de turno no núcleo; especializações como upgrades na Fase 8 | **Aprovado** |
| **2** | Autonomia do Critical Mode | Semi-automático: filtra UI automaticamente, mas só replaneja tarefas com 1 clique de confirmação | **Aprovado** |
| **3** | Fórmula de Pressure | Escala 0–100 ponderada por atrasos + overbooking + dívida de backlog; nunca remove XP nem Shadow Points | **Aprovado** |
| **4** | Seleção de Recovery Missions | Diagnóstico de causa-raiz + menu curto de 3 opções (combinável com catálogo pessoal) | **Aprovado** |
| **5** | Validade de Surprise Missions | Variável conforme tipo e frequência (diárias até fim do dia; semanais por 48–72h/fim da run) | **Aprovado** |
| **6** | Moeda de recompensa | **Shadow Points (`SP`)** — separada do XP, com `Permanent Vault` + `Cycle Wallet` | **Aprovado** |
| **7** | Integrações prioritárias | **Nextcloud Calendar (CalDAV)** · **Home Assistant** (sensores/visualizador de estado da casa) · **Obsidian / Markdown** (documentação do sistema e reviews) | **Aprovado** |

---

## 9. Opções Paralelas — Backlog para Análise Pós-Build Inicial

Itens intencionalmente estacionados fora do caminho crítico para serem avaliados **somente após testar a Build Inicial (Fase 3) no dia a dia**, escolhendo apenas o que gerar valor real:

### A. Integrações e Ecossistema Self-Hosted
* **Notificações dedicadas:** bot no **Telegram**, **ntfy** ou **Gotify** com botões de ação rápida (`Complete` / `Snooze` / `Skip`) para *Surprise Missions* e *Quick Capture* fora de casa.
* **Finanças pessoais:** integração com **Firefly III** ou **Actual Budget** para alimentar o recurso `Money` e vincular o `Permanent Vault` de `Shadow Points` a metas reais de poupança.
* **Código e Projetos:** sincronização com **GitHub / Gitea / Forgejo** (issues/PRs virando etapas de *Boss Quests* técnicas).
* **Orquestração externa:** gatilhos via **n8n** ou **MQTT** (ex.: concluir limpeza de um cômodo no LIFE QUEST atualiza instantaneamente sensores MQTT no Home Assistant e ajusta luzes/cenas).
* **Alternativas de documentação/notas:** além de **Obsidian**, avaliar compatibilidade com **Logseq**, **SilverBullet** ou **Trilium** usando a mesma camada de arquivos Markdown/Git como formato universal.

### B. Visualizador Doméstico no Home Assistant (Expansões Futuras)
* **Mapa de Calor / Planta da Casa (*Floorplan Card*):** cada cômodo (*sala*, *quarto*, *banheiro*, *cozinha*) mudando de cor conforme o tempo desde a última *Routine Quest* (`Limpo`, `Atenção`, `Precisa de limpeza`).
* **Botões físicos / NFC Tags:** encostar o celular em uma tag NFC na cozinha ou apertar um botão Zigbee no banheiro para iniciar/parar o *Quest Timer* ou concluir a ocorrência no LIFE QUEST.
* **Presença residencial:** usar o sensor `person.home` do Home Assistant como sinal extra no *Hybrid Availability* para disparar *Surprise Missions* domésticas apenas quando você estiver em casa.

### C. Mecânicas de Jogo & Economia Alternativas
* **Conversão real de Shadow Points:** regra opcional de vínculo financeiro (ex.: `X SP = R\$ Y` reservados para lazer/objetivo).
* **Multiplicadores de Combo / Streak suave:** bônus temporário de `Shadow Points` por consistência semanal (sem punição de XP ao quebrar).
* **Especialização profunda de trabalhadores:** testar na prática se vale criar classes (*Deep Work*, *Admin*, *Criativo*, *Casa*) ou manter genéricos com upgrades.
* **Drones / Automações Idle:** agentes configuráveis que fazem triagens sugeridas, preparam planos semanais ou agrupam micro-tarefas por contexto.
* **Desafios de Temporada (*Season Challenges*):** objetivos opcionais de 90 dias com badges e desbloqueios cosméticos no painel.

### D. UX, Mobile e Infraestrutura
* **PWA (Progressive Web App):** instalar o LIFE QUEST na tela inicial do celular com suporte a *Quick Capture* offline e notificações web push.
* **Modo Foco / Pomodoro integrado:** visualização minimalista em tela cheia para o *Quest Runner* com sons ambientes opcionais.
* **Migração de fila de background:** avaliar se a fila em PostgreSQL atende bem ou se vale ativar o perfil `full` com **Redis/Valkey + Celery**.
* **Exportação & Backup automático:** snapshot diário do PostgreSQL + espelhamento automático de *Run Reviews* e documentação em Markdown para o cofre do Obsidian / repositório Git.

