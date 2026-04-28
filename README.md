# LifeMap AI

LifeMap AI is a voice-first life and career planning application with a Flutter mobile client and an async FastAPI backend.

## Monorepo Structure

- `backend/` FastAPI application, services, migrations, and tests.
- `mobile/` Flutter Android-first app.
- `infra/` Terraform, nginx, systemd, and deployment scripts.
- `docs/` Architecture and protocol documentation.

## Quick Start

1. Copy `.env.example` to `backend/.env` and fill values.
2. Start local dependencies:
   - `docker compose up -d db`
3. Run backend:
   - `cd backend && uv sync && uv run uvicorn app.main:app --reload`
4. Run mobile app:
   - `cd mobile && flutter pub get && flutter run`

## Core Goals

- Voice loop p95 under 2.5 seconds.
- Honest, realistic, structured planning output.
- Provider-agnostic LLM orchestration (OpenAI primary, Anthropic fallback).
