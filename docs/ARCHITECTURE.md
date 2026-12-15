---
title: LIFE QUEST — Arquitetura Técnica (Fase 2)
tags:
  - lifequest
  - architecture
  - django
  - self-hosted
status: active
---

# Arquitetura Técnica — Monólito Modular Self-Hosted

Voltar para [[00_INDEX]] · Ver [[IDEA_0.3_BLUEPRINT]]

## Princípios Arquiteturais
1. **Monólito Modular:** cada domínio vive em um app Django isolado sob `apps/`, com regras de negócio centralizadas em `services.py` (nunca espalhadas em views ou templates).
2. **Ledgers Imutáveis (*Append-Only*):**
   - `XPTransaction` (`apps/progression`) nunca permite exclusão nem valores negativos (Lei: *No XP Loss*).
   - `RewardTransaction` (`apps/economy`) registra créditos e resgates de **Shadow Points (`SP`)** separando `Permanent Vault` e `Cycle Wallet`.
3. **Feature Flags por Usuário e Ambiente:** módulos futuros (`worker_allocation`, `pressure_engine`, `surprise_triggers`, `integrations`) podem ser ligados/desligados sem alterar o banco nem quebrar o fluxo básico.
4. **Identidade Única de Quests:** `Quest` (definição) → `QuestOccurrence` (instância em um ciclo) → `QuestStep` (etapas) → `ExecutionSession` (tempo real cronometrado).

## Módulos da Fase 2
| Módulo | Responsabilidade |
| :--- | :--- |
| `apps/core` | Perfil do jogador, preferências de horários silenciosos, *feature flags* e `/health/`. |
| `apps/campaigns` | `Campaign`, `Season`, `Run` (Daily/Weekly/Monthly), `RunReview`, `MigrationRecord` e `RunEngine`/`MigrationEngine`. |
| `apps/quests` | `Quest` (Objective/Routine/Boss/Recovery), `QuestOccurrence`, `QuestStep`, `ExecutionSession` e `home_zone` (preparado para Home Assistant). |
| `apps/progression` | 6 `LifeSegment`, `SkillTree`, `SkillNode`, `XPTransaction`, `Milestone`, `Achievement` e `ProgressionEngine`. |
| `apps/economy` | `RewardWallet` (`permanent_vault` e `cycle_wallet`), `RewardTransaction`, `RewardItem` e `EconomyEngine` (Shadow Points). |
| `apps/integrations` | Contratos `BaseConnector`, `IntegrationConnection`, `ExternalEvent` e stubs para Nextcloud CalDAV, Home Assistant e Obsidian/Markdown. |
