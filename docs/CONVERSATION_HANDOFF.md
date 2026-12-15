# LIFE QUEST — Conversation & Project Handoff Package

Use este documento + o arquivo compactado `lifequest_handoff_bundle.zip` (ou o repositório Git `lifequest/`) para continuar o projeto sem perder contexto em outra conta **Antigravity**.

---

## 1. Resumo Completo da Conversa (Linha do Tempo)

1. **Visão Inicial & Roadmap (Prompt 1):**
   - Definido o projeto **LIFE QUEST**: sistema pessoal de gerenciamento da vida *self-hosted* em container, servindo como **Life Control Panel** gamificado inspirado em *roguelikes*, *board games* (*worker placement*) e *idle games*.
   - Stack definida: **Python / Django (monólito modular) + PostgreSQL + HTMX + Tailwind + DaisyUI + Docker Compose + Caddy** (+ Redis/Valkey/Celery apenas quando necessário).
   - Regra central: *"o jogo deve ajudar a vida, não transformar a vida em uma obrigação de jogar."*

2. **Consolidação da Linhagem (IDEA 0.1 + IDEA 0.2 → IDEA 0.3 — Antigravity Joins):**
   - **IDEA 0.1 (*The Roguelike Life System* — checkpoint inviolável):**
     - Hierarquia `Campaign → Season (90d) → Monthly Chapter → Weekly Expedition → Daily Run → Quests`.
     - 6 Árvores Permanentes de Vida (`Personal`, `Professional`, `Hobby`, `Relationship`, `Mental`, `Spiritual`) com subárvores personalizáveis + 6 Atributos Globais não-morais.
     - Separação entre **XP** (execução, ledger imutável `XPTransaction`, *No XP Loss*, *No Skill Decay*), **Skill Progression**, **Milestones** e **Achievements** + **Recovery XP** por retomada.
     - **Quest Migration** no *Extraction & Review* (`Carry Forward`, `Backlog`, `Someday`, `Reassess`, `Cancelled`) com alerta anti-estagnação após 3 *Carry Forwards*.
     - **Boss Quests**, **Random Events** e **Safe Mode**.
   - **IDEA 0.2 (*The Living Quest System*):**
     - `Objective Quests` vs `Routine Quests` (frequência em janela temporal).
     - Separação estrita `Quest` ≠ `QuestOccurrence` ≠ `QuestStep` ≠ `ExecutionSession` (cronômetro com execução completa, parcial e interrompida).
     - `Automatic Trigger Engine` com **Hybrid Availability** (Calendar + Behavior + Preferences).
     - **Hybrid Reward Economy** (`Permanent Vault` + `Cycle Wallet`, sem confisco silencioso no fim do ciclo).
   - **IDEA 0.3 (*Antigravity Joins* — Baseline Aprovado):**
     - **Moeda oficial de recompensas:** **Shadow Points (`SP`)**.
     - **5 Regras Fechadas (Baseline v0.3):**
       1. Trabalhadores genéricos com atributos de turno no núcleo; especializações como upgrades na Fase 8.
       2. *Critical Mode* semi-automático (filtra a UI automaticamente em `Pressure >= 85`, mas só replaneja tarefas após 1 clique de confirmação).
       3. Fórmula de `Pressure` `0–100` (atrasos + overbooking + dívida de backlog), nunca remove XP nem `Shadow Points`.
       4. *Recovery Missions* por diagnóstico de causa-raiz + menu curto de 3 opções.
       5. Validade variável de *Surprise Missions* conforme tipo e frequência.
     - **Integrações prioritárias:**
       1. **Nextcloud Calendar (CalDAV)** — bloqueia *Time Workers* e alimenta *Hybrid Availability*.
       2. **Home Assistant** — integração bidirecional + publicação de estado de rotinas da casa (`home_zone`: ex.: *sala limpa*, *quarto limpo*) para visualizadores/cards no Home Assistant.
       3. **Obsidian / Markdown Vault** — documentação viva do sistema em `docs/` e exportação automática de *Run Reviews* em `.md`.
     - **Estratégia de produto:** *"funcionar primeiro, evoluir pelo uso real"* — módulos desacoplados e controlados por *feature flags*, com uma lista separada de **Opções Paralelas** (`docs/PARALLEL_OPTIONS.md`) estacionada para avaliação somente após o uso da Build Inicial (Fase 3).

3. **Fase 2 — Core Architecture (Concluída e Testada):**
   - Repositório Git inicializado em `/home/antigravity/lifequest` com 91+ arquivos, migrations aplicadas, `manage.py check` limpo, perfis `docker compose` (`mvp` e `full`) validados e **7 testes passando em `pytest` (0 warnings)**.

---

## 2. Estado Atual do Código (`lifequest/`)

| Caminho | Conteúdo |
| :--- | :--- |
| `Dockerfile`, `docker-compose.yml`, `docker/Caddyfile`, `docker/entrypoint.sh` | Empacotamento self-hosted (`mvp`: Postgres + Django + Caddy; `full`: + Valkey/Redis). |
| `config/` | `settings.py` (Postgres + fallback SQLite + feature flags + Shadow Points), `urls.py`, `wsgi.py`, `asgi.py`. |
| `apps/core/` | `PlayerProfile` (quiet hours, `safe_mode_active`, `feature_flags` via HTMX), `/health/`, `bootstrap_campaign` CLI, Control Panel Dashboard. |
| `apps/campaigns/` | `Campaign`, `Season`, `Run`, `RunReview`, `MigrationRecord`, `RunEngine`, `MigrationEngine`. |
| `apps/quests/` | `Quest` (inclui `home_zone`), `QuestOccurrence`, `QuestStep`, `ExecutionSession`, `QuestExecutionEngine`. |
| `apps/progression/` | 6 `LifeSegment`, `SkillTree`, `SkillNode`, ledger imutável `XPTransaction`, `Milestone`, `Achievement`, `ProgressionEngine`. |
| `apps/economy/` | `RewardWallet` (`Permanent Vault` + `Cycle Wallet`), `RewardItem`, ledger imutável `RewardTransaction` (`Shadow Points`), `EconomyEngine`. |
| `apps/integrations/` | `IntegrationConnection`, `ExternalEvent`, `NextcloudCalDAVConnector`, `HomeAssistantConnector` (com `/integrations/api/home-zones/`), `ObsidianMarkdownConnector` (`export_run_review`). |
| `templates/` | Base e telas iniciais em **HTMX + Tailwind + DaisyUI** (`night` theme). |
| `docs/` | Vault Markdown pronto para abrir no **Obsidian** (`00_INDEX.md`, `IDEA_0.3_BLUEPRINT.md`, `ARCHITECTURE.md`, `INTEGRATIONS.md`, `PARALLEL_OPTIONS.md`, `CONVERSATION_HANDOFF.md`). |
| `tests/test_core_engines.py` | 7 testes cobrindo bootstrap, imutabilidade dos ledgers, Recovery XP, Shadow Points split/resgate/transferência, steps/timer/idempotência, Quest Migration + export Obsidian, e Home Assistant zones + views. |

---

## 3. Prompt Pronto para Colar na Outra Conta Antigravity

Copie o bloco abaixo junto com o upload de `lifequest_handoff_bundle.zip` (ou link do repositório GitHub):

```text
Estou continuando o desenvolvimento do projeto LIFE QUEST a partir de outra sessão Antigravity.

Anexei o pacote `lifequest_handoff_bundle.zip` (repositório completo + pasta `docs/` com o Blueprint v0.3 em `docs/IDEA_0.3_BLUEPRINT.md` e o histórico completo em `docs/CONVERSATION_HANDOFF.md`).

Resumo do estado atual:
- Fase 1 (Game Design Blueprint — IDEA 0.3) aprovada.
- Fase 2 (Core Architecture: Django modular + PostgreSQL + Docker Compose + ledgers imutáveis de XP e Shadow Points + conectores base para Nextcloud Calendar, Home Assistant e Obsidian + 7 testes passando) concluída.
- Diretriz principal: "funcionar primeiro, evoluir pelo uso real" (sistema modular e aberto a mudanças).

Por favor:
1. Extraia o projeto (se enviado em zip), leia `docs/CONVERSATION_HANDOFF.md` e `docs/IDEA_0.3_BLUEPRINT.md`, e valide o ambiente rodando `pytest`.
2. Inicie a **Fase 3 — First Playable (Build Inicial / MVP v0.1)**:
   - Cadastro e edição de Objective Quests e Routine Quests pela UI (com etapas, `home_zone` opcional, XP e Shadow Points).
   - Daily Board e Weekly Board interativos com HTMX (criar, iniciar, concluir e filtrar missões).
   - Quest Runner com checklist de etapas e cronômetro real (`start`/`pause`/`stop` salvando `ExecutionSession`).
   - Extraction & Review Wizard guiado para encerrar a Daily/Weekly Run e aplicar Quest Migration (`Carry Forward`, `Backlog`, `Someday`, `Reassess`, `Cancelled`), com opção de exportar o review em Markdown para `docs/exports/`.
   - Testes automatizados cobrindo todo o fluxo jogável da Fase 3.
```
