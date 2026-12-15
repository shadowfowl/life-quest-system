---
title: LIFE QUEST — Contrato de Integrações Prioritárias
tags:
  - lifequest
  - integrations
  - nextcloud
  - home-assistant
  - obsidian
status: planned
---

# Integrações Prioritárias

Voltar para [[00_INDEX]] · Ver [[ARCHITECTURE]]

## 1. Nextcloud Calendar (CalDAV) — Fase 5
- **Objetivo:** importar compromissos reais para bloquear *Time Workers* e alimentar a disponibilidade híbrida.
- **Mapeamento:** evento CalDAV → `ExternalEvent(provider="nextcloud_caldav")` → bloqueio de agenda no `allocation` engine.

## 2. Home Assistant — Fase 6
- **Objetivo:** integrar o estado real da casa com rotinas domésticas e permitir **visualizadores no Home Assistant** (ex.: *sala limpa*, *quarto limpo*, *banheiro limpo*).
- **Preparação já presente na Fase 2:** o modelo `Quest` já suporta o campo opcional `home_zone` (ex.: `sala`, `quarto`, `cozinha`, `banheiro`) e a API interna já reserva o contrato de publicação de estado (`clean`, `due_soon`, `overdue`, `last_completed_at`).

## 3. Obsidian / Markdown Vault — Fase 2 (Docs) & Fase 5 (Sync)
- **Objetivo:** documentação viva do próprio sistema + exportação automática de *Run Reviews* em Markdown.
- **Formato:** arquivos `.md` com frontmatter YAML e `[[wikilinks]]` em `docs/` e `docs/exports/`.
