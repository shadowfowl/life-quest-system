# LIFE QUEST — Self-Hosted Life Control Panel

**LIFE QUEST** é um sistema pessoal de gerenciamento da vida *self-hosted* em container, inspirado em *roguelikes*, *board games* (*worker placement*) e *idle games*, construído em **Django modular + PostgreSQL + HTMX + Tailwind/DaisyUI**.

## Estrutura do Projeto

- `config/` — Configurações Django, URLs, WSGI/ASGI e roteamento principal.
- `apps/core/` — Configurações de usuário, *feature flags* modulares e *healthcheck*.
- `apps/campaigns/` — `Campaign`, `Season`, `Run` (Daily/Weekly/Monthly), `RunReview` e `MigrationRecord`.
- `apps/quests/` — `Quest`, `QuestOccurrence`, `QuestStep` e `ExecutionSession`.
- `apps/progression/` — 6 `LifeSegment`, `SkillTree`, `SkillNode`, `XPTransaction` (ledger imutável), `Milestone`, `Achievement` e `ProgressionEngine`.
- `apps/economy/` — `RewardWallet` (`Permanent Vault` + `Cycle Wallet`), `RewardTransaction` (ledger imutável em **Shadow Points**) e `RewardItem`.
- `apps/integrations/` — Contratos hexagonais de conectores (Nextcloud Calendar CalDAV, Home Assistant e Obsidian/Markdown).
- `docs/` — Documentação viva em Markdown pronta para abrir diretamente como cofre/pasta no **Obsidian**.

## Rodando com Docker Compose (Self-Hosted)

```bash
cp .env.example .env
# Perfil MVP (PostgreSQL + Django Web + Caddy)
docker compose --profile mvp up --build -d

# Criar usuário inicial e popular campanha padrão
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py bootstrap_campaign <username>
```

## Rodando localmente (Desenvolvimento / Testes)

```bash
source .venv/bin/activate
python manage.py migrate
python manage.py runserver
pytest
```
