# Pebble

Intelligent Discord assistant with RAG document retrieval, GPT-4o vision analysis, and productivity integrations.

## Features

- **AI Chat** — Natural language conversation with conversation memory
- **RAG** — Ingest documents (PDF, text, web), query them with AI-augmented answers and source citations
- **Vision** — Analyze images using GPT-4o multimodal capabilities
- **GitHub** — Browse repos, issues, and pull requests
- **Notion** — Search, read, and create pages
- **Google Docs** — Read and summarize documents
- **Weather** — Current conditions and 5-day forecasts
- **News** — Topic search and top headlines

## Quick Start

```bash
# 1. Install dependencies
python -m venv venv && source venv/bin/activate
make install-dev

# 2. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 3. Run the bot
make run
```

## Required API Keys

| Key | Source | Required |
|-----|--------|----------|
| `DISCORD_TOKEN` | [Discord Developer Portal](https://discord.com/developers/applications) | Yes |
| `OPENAI_API_KEY` | [OpenAI Platform](https://platform.openai.com/api-keys) | Yes |
| `PINECONE_API_KEY` | [Pinecone Console](https://app.pinecone.io/) | Yes |
| `GITHUB_TOKEN` | [GitHub Settings](https://github.com/settings/tokens) | For /github commands |
| `NOTION_TOKEN` | [Notion Integrations](https://www.notion.so/my-integrations) | For /notion commands |
| `OPENWEATHER_API_KEY` | [OpenWeatherMap](https://openweathermap.org/api) | For /weather commands |
| `NEWS_API_KEY` | [NewsAPI](https://newsapi.org/) | For /news commands |

## Discord Bot Setup

1. Create an application at the [Discord Developer Portal](https://discord.com/developers/applications)
2. Under "Bot", enable **Message Content Intent**
3. Generate an invite URL under "OAuth2 > URL Generator":
   - Scopes: `bot`, `applications.commands`
   - Permissions: Send Messages, Embed Links, Attach Files, Read Message History
4. Invite the bot to your server using the generated URL

## Architecture

```mermaid
graph TB
    subgraph Discord
        U[Users] -->|slash commands| D[Discord API]
    end

    subgraph Pebble Bot
        D -->|events| B[PebbleBot]
        B --> SC[ServiceContainer]

        subgraph Cogs
            C1[Chat]
            C2[RAG]
            C3[Vision]
            C4[GitHub]
            C5[Notion]
            C6[Google Docs]
            C7[Weather]
            C8[News]
            C9[Admin]
        end

        subgraph Services
            LLM[LLM Service]
            EMB[Embeddings Service]
            VS[Vector Store]
            RP[RAG Pipeline]
            CM[Conversation Memory]
        end

        B --> Cogs
        Cogs --> Services
        RP --> LLM
        RP --> EMB
        RP --> VS
    end

    subgraph External APIs
        LLM -->|chat + vision| OAI[OpenAI GPT-4o]
        EMB -->|text-embedding-3-small| OAI
        VS -->|upsert / query| PC[Pinecone]
        C4 --> GH[GitHub API]
        C5 --> NT[Notion API]
        C6 --> GD[Google Docs]
        C7 --> OW[OpenWeatherMap]
        C8 --> NA[NewsAPI]
    end
```

### RAG Pipeline Flow

```mermaid
graph LR
    subgraph Ingestion
        A[File / URL] --> B[DocumentLoader]
        B --> C[Chunker<br/>1000 tokens, 200 overlap]
        C --> D[Embeddings<br/>text-embedding-3-small]
        D --> E[Pinecone<br/>namespace=guild_id]
    end

    subgraph Query
        Q[User Question] --> F[Embed Query]
        F --> G[Vector Search<br/>top_k=5]
        G --> H[Build Augmented Prompt]
        H --> I[GPT-4o Generate]
        I --> J[Discord Response<br/>with source citations]
    end
```

### Project Structure

```
bot/
├── main.py           # Entry point
├── config.py         # Environment config (pydantic-settings)
├── core/
│   ├── bot.py        # PebbleBot + ServiceContainer
│   └── errors.py     # Global error handler
├── services/         # AI & infrastructure services
│   ├── llm.py        # OpenAI GPT-4o (chat + vision)
│   ├── embeddings.py # OpenAI text-embedding-3-small
│   ├── vector_store.py   # Pinecone wrapper
│   ├── rag_pipeline.py   # Ingest + query orchestration
│   ├── document_loader.py # File parsing + chunking
│   └── conversation.py   # Per-channel memory
├── cogs/             # Slash command handlers (one per feature)
└── utils/            # Formatters, chunking, rate limiting
```

## Testing

```bash
make test              # All tests
make test-cov          # With coverage
python -m pytest tests/test_services/test_rag_pipeline.py -v  # Single file
```
