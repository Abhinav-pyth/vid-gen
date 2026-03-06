# UIPro

## What This Is

UIPro is a CLI tool that scaffolds full-stack AI-powered applications. Developers run `uipro init --ai claude` and get a fully working app with chat, RAG/document Q&A, AI agents, and MCP integration — just add an API key and go. It supports multiple frameworks (Next.js, React+Vite, Python/FastAPI, Node/Express) and multiple AI providers (Claude, local models).

## Core Value

Zero-to-working-AI-app in one command — a developer runs `uipro init`, picks their stack, and gets a runnable application with real AI features, not just boilerplate.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] CLI scaffolds a full-stack AI app from a single command
- [ ] Interactive init wizard asks framework, AI provider, features, and vector store
- [ ] Supports Next.js, React+Vite, Python/FastAPI, Node/Express as framework options
- [ ] Supports Claude (Anthropic) and local models (Ollama) as AI providers
- [ ] Scaffolded app includes working chat interface with streaming responses
- [ ] Scaffolded app includes RAG/document Q&A pipeline (upload, embed, retrieve, answer)
- [ ] Scaffolded app includes AI agent workflows with tool use
- [ ] Scaffolded app includes MCP (Model Context Protocol) server/client scaffolding
- [ ] Vector store is configurable during init (embedded SQLite-vec, Pinecone, Weaviate, etc.)
- [ ] Scaffolded app runs immediately after init — add API key and go
- [ ] CLI is a TypeScript Node.js tool distributed via npm (`npm install -g uipro`)

### Out of Scope

- OpenAI/Gemini provider support — focus on Claude + local models for v1
- Production deployment configs (CI/CD, Docker, auth) — v1 focuses on dev experience
- Mobile app templates — web-first
- Visual UI builder / drag-and-drop — CLI-only for v1

## Context

- The AI app development space is fragmented — developers cobble together chat UIs, RAG pipelines, vector stores, and agent frameworks from scratch each time
- Existing scaffolders (create-next-app, Vite) don't include AI features
- MCP is an emerging standard for AI tool use that developers want to adopt but find complex to set up
- Target audience is developers who know what they want to build but don't want to write AI integration boilerplate

## Constraints

- **Distribution**: npm package — must work cross-platform (Windows, macOS, Linux)
- **Templates**: Each framework × feature combination needs a working template
- **AI Provider abstraction**: Must cleanly swap between Claude API and local models without template duplication
- **Zero config**: Scaffolded apps must run with minimal setup (ideally just an API key env var)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| TypeScript CLI via npm | Matches target audience (JS/TS developers), easy distribution | — Pending |
| Claude + local models only for v1 | Focus on quality over breadth; Claude is primary, local for privacy/offline | — Pending |
| Configurable vector store | Different projects have different needs; don't force one choice | — Pending |
| Full working app, not skeleton | The "wow" moment is running the app immediately, not reading TODOs | — Pending |

---
*Last updated: 2026-03-06 after initialization*
