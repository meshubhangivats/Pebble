# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Pebble is an intelligent Discord assistant bot with RAG-based document retrieval, GPT-4o vision analysis, and productivity integrations (GitHub, Notion, Google Docs, Weather, News). Built with discord.py 2.x using slash commands.

## Commands

```bash
make install          # Install production dependencies
make install-dev      # Install dev dependencies (includes ruff, pytest)
make run              # Start the bot (python -m bot.main)
make lint             # Lint with ruff
make format           # Format with ruff
make test             # Run all tests
make test-cov         # Run tests with coverage report

# Single test
python -m pytest tests/test_services/test_llm.py -v
python -m pytest tests/test_services/test_rag_pipeline.py::test_query_retrieves_and_generates -v

# Docker
docker compose up -d  # Run bot in container
```

## Architecture

### Service Container Pattern

All AI/infrastructure services are initialized once at startup and injected into cogs via `bot.services`:

```
bot/main.py → PebbleBot(config) → setup_hook():
    ServiceContainer.initialize() → creates LLM, Embeddings, VectorStore, RAGPipeline, ConversationMemory
    load_extension("bot.cogs.*") → each cog accesses self.bot.services
```

### Layer Responsibilities

- **`bot/config.py`** — Single `Settings` class (pydantic-settings) loads all env vars from `.env`
- **`bot/core/bot.py`** — `PebbleBot` subclasses `commands.Bot`, owns `ServiceContainer`, loads all cogs in `setup_hook`
- **`bot/services/`** — Async service classes (LLM, Embeddings, VectorStore, RAGPipeline, ConversationMemory). Stateless except ConversationMemory.
- **`bot/cogs/`** — Discord slash command handlers. Each cog is a `commands.Cog` with an `async def setup(bot)` entry point. Cogs orchestrate services but contain no business logic.
- **`bot/utils/`** — Pure utilities (chunking, Discord formatters, rate limiter)

### RAG Data Flow

**Ingestion:** File/URL → `DocumentLoader` (extract text) → `recursive_chunk()` → `EmbeddingsService.embed_batch()` → `VectorStore.upsert(namespace=guild_id)`

**Query:** Question → `EmbeddingsService.embed()` → `VectorStore.query(top_k=5)` → build augmented prompt → `LLMService.chat()` → Discord embed with source citations

Pinecone namespaces are keyed by `guild_id` for server isolation.

### Cog ↔ Slash Command Mapping

| Cog | Commands |
|-----|----------|
| admin | `/ping`, `/status`, `/clear` |
| chat | `/ask`, `/summarize` |
| rag | `/ingest`, `/ingest-file`, `/query`, `/sources` |
| vision | `/analyze`, `/analyze-url` |
| github | `/github-issues`, `/github-pr`, `/github-repo` |
| notion | `/notion-search`, `/notion-page`, `/notion-create` |
| gdocs | `/gdocs-read`, `/gdocs-summarize` |
| weather | `/weather`, `/forecast` |
| news | `/news`, `/headlines` |

## Key Design Decisions

- **Async everywhere** — discord.py is async; all services use `AsyncOpenAI` and `aiohttp`
- **Cog isolation** — each cog handles its own command group; adding a new integration = add one file to `bot/cogs/` and register in `COGS` list in `bot/core/bot.py`
- **Conversation memory** — in-memory sliding window per channel (no persistence; designed for Redis upgrade later)
- **Error handling** — `bot/core/errors.py` is a global cog that catches all `AppCommandError` types

## Environment Setup

Copy `.env.example` to `.env` and fill in API keys. Only `DISCORD_TOKEN` and `OPENAI_API_KEY` and `PINECONE_API_KEY` are required for core functionality. Integration cogs degrade gracefully if their API keys are missing.
