# Feature Landscape

**Domain:** CLI scaffolding tool for AI-powered full-stack applications
**Researched:** 2026-03-06
**Overall confidence:** HIGH

## Competitive Landscape Summary

Research covered the following tools to establish what the market expects:

| Tool | Focus | Stars | Key Differentiator |
|------|-------|-------|--------------------|
| **create-llama** (LlamaIndex) | RAG/agent apps | 1.3k | Pre-configured use cases (Agentic RAG, Data Analysis, Report Gen) |
| **Vercel AI SDK + templates** | Streaming AI chat | N/A (ecosystem) | Provider-agnostic streaming, React hooks, structured outputs |
| **project-kickoff** | Multi-language scaffolding | small | 14 presets, 5 languages, broadest framework coverage |
| **@ainative/ai-kit-cli** | Full AI app ecosystem | alpha | 14 npm packages, agent/tool generation, multi-framework |
| **AI Elements (Vercel)** | Chat UI components | 1.7k | shadcn/ui registry, streaming-native components |
| **mcp-create-tool** (Agentico) | MCP server scaffolding | small | Focused purely on MCP tool creation |

Sources: [create-llama](https://github.com/run-llama/create-llama), [Vercel AI SDK](https://ai-sdk.dev/docs/introduction), [Vercel Templates](https://vercel.com/templates/ai), [project-kickoff](https://github.com/abe238/project-kickoff), [AI Elements](https://github.com/vercel/ai-elements), [mcp-create-tool](https://github.com/agentico-dev/mcp-create-tool), [@ainative/ai-kit-cli](https://www.npmjs.com/package/%40ainative%2Fai-kit-cli)

---

## Table Stakes

Features users expect from any CLI scaffolding tool in the AI app space. Missing any of these means the tool feels incomplete or amateur.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Interactive init wizard** | Every competitor has one (create-llama, project-kickoff, ai-kit-cli). Users expect guided setup, not raw flags. | Medium | Use Inquirer/Prompts. Support non-interactive mode via CLI flags too. |
| **Working app on first run** | create-llama: `npm run dev` works immediately. This is THE value prop -- "add API key and go." Broken scaffolds kill trust instantly. | High | Must test every framework x feature combination. This is the hardest constraint. |
| **Streaming chat interface** | Vercel AI SDK made streaming the default. Non-streaming chat feels broken in 2026. Every AI template includes it. | Medium | Use SSE or WebSocket. Vercel AI SDK's `useChat` hook is the gold standard pattern. |
| **Framework choice** | create-llama: Next.js + FastAPI. project-kickoff: 14 frameworks. At minimum, Next.js and one Python option. | High | Next.js is mandatory. Python/FastAPI is mandatory. Others are differentiators. |
| **AI provider selection** | create-llama defaults to OpenAI with `--ask-models`. Vercel AI SDK is provider-agnostic. Users expect to pick their provider. | Medium | Provider abstraction layer needed. Claude + Ollama for v1 per PROJECT.md. |
| **Environment-based config** | All competitors use `.env` files for API keys and model config. create-llama uses `MODEL_PROVIDER`, `MODEL`, etc. | Low | `.env.example` with clear variable names. Copy, add key, run. |
| **TypeScript support** | Industry standard for JS/TS projects. Every competitor scaffolds TypeScript by default. | Low | TypeScript everywhere (CLI and generated code). |
| **Pre-built chat UI components** | create-llama uses shadcn/ui. AI Elements exists specifically for this. Users expect a polished chat interface, not a bare textarea. | Medium | Use shadcn/ui + Tailwind. Don't build custom -- use the ecosystem. |
| **Document/data ingestion** | create-llama: drop files in `data/` folder, run `npm run generate`. RAG without data loading is useless. | Medium | Support PDF, text, CSV, Markdown at minimum. |
| **Vector store configuration** | create-llama and project-kickoff both offer vector store selection. Users have existing infra preferences. | Medium | Embedded default (SQLite-vec or ChromaDB) + cloud options (Pinecone, etc.) |
| **Git initialization** | Standard for all scaffolding tools. `.gitignore` that excludes `.env`, `node_modules`, vector store data. | Low | Include sensible `.gitignore` from day one. |
| **Package manager detection** | create-next-app, create-llama all detect npm/yarn/pnpm. Users have strong preferences. | Low | Detect from lockfile or ask. Support npm, yarn, pnpm. |

---

## Differentiators

Features that would set UIPro apart from existing tools. Not expected, but create competitive advantage.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **MCP server/client scaffolding** | No competitor does this well. mcp-create-tool is MCP-only (no full app). create-llama has zero MCP support. This is UIPro's biggest gap to fill. | High | MCP is emerging standard for AI tool use. First-mover advantage is real. Include working MCP server + client that the chat agent can call. |
| **AI agent workflows with tool use** | create-llama has "Agentic RAG" use case. Vercel AI SDK has tool calling. But none scaffold a *complete working agent with custom tools* out of the box. | High | Scaffold an agent that can use tools (web search, calculator, file read) as a working example. Not just the plumbing -- actual tools. |
| **Multi-framework from one CLI** | create-llama: Next.js OR FastAPI. project-kickoff: many frameworks but shallow AI integration. UIPro can go deep on AI across multiple frameworks. | High | React+Vite and Node/Express in addition to Next.js and FastAPI. Same AI features across all. |
| **Claude-first with local fallback** | Every competitor defaults to OpenAI. Claude-first positioning is unique. Ollama fallback for privacy/offline is underserved. | Medium | Not just "supports Claude" -- optimized for Claude. Tool use, long context, artifacts pattern. |
| **Composable feature selection** | create-llama: pick a use case (RAG OR agent). UIPro: pick features a la carte (chat AND RAG AND agents AND MCP). Mix and match. | High | Feature flags during init. Each feature is a module that composes cleanly. This is the hardest architecture challenge. |
| **RAG pipeline with embedded vector store** | create-llama requires external services for vector search. UIPro can include SQLite-vec or similar that works with zero external dependencies. | Medium | True zero-config: no Docker, no external DB. Embedded vector store that "just works" for development. Upgrade path to cloud providers. |
| **`uipro add` command** | Post-scaffold feature addition. "I started with chat, now I want RAG." No competitor does this well. | High | Incremental feature addition without re-scaffolding. Like `shadcn add` but for AI features. |
| **Provider abstraction layer** | Vercel AI SDK does this at the library level. UIPro can do it at the *template* level -- swap providers without changing app code. | Medium | Abstract interface that works identically for Claude API and Ollama. Generated code uses the abstraction, not raw SDK calls. |
| **Built-in observability hooks** | @ainative/ai-kit has observability package. Most scaffolders ignore this. Token usage, latency, error tracking from day one. | Medium | Structured logging of AI calls. Token counting. Cost estimation. Optional dashboard component. |
| **Prompt management system** | No scaffolding tool includes this. Prompts are hardcoded strings in every template. | Low | Centralized prompt files/configs that can be version-controlled and A/B tested. Simple but valuable pattern. |

---

## Anti-Features

Features to explicitly NOT build. These are traps that waste effort or dilute the product.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Visual UI builder / drag-and-drop** | Completely different product category (Bolt.new, v0, Lovable). Dilutes CLI focus. Massive scope. | Stay CLI-only. The generated code IS the customization surface. |
| **OpenAI/Gemini provider support in v1** | Per PROJECT.md, out of scope. Breadth kills quality. Every competitor already defaults to OpenAI -- competing on their turf is pointless. | Claude + Ollama only. Provider abstraction layer makes adding others later trivial. |
| **Production deployment configs** | CI/CD, Docker, Kubernetes, auth systems are each their own product. create-llama's Vercel deploy is the exception (they own Vercel). | Focus on dev experience. Add a "deployment guide" doc, not deployment automation. |
| **Custom LLM training/fine-tuning** | create-llm exists for this. Completely different user need. | Scaffolded apps consume models, not train them. |
| **Plugin/extension marketplace** | Premature abstraction. The ecosystem doesn't exist yet. | Composable features via CLI flags. Extensibility through code, not plugins. |
| **Authentication/authorization system** | Auth is a solved problem (Clerk, Auth.js, Supabase Auth). Scaffolding auth badly is worse than not having it. | Recommend auth solutions in generated README. Maybe add as future `uipro add auth` feature. |
| **Real-time collaboration** | Multiplayer editing is a massive engineering effort (CRDTs, WebSockets). Not related to AI scaffolding. | Single-user apps. Collaboration is the user's problem to solve. |
| **Mobile app templates** | Per PROJECT.md, out of scope. Web-first makes sense for AI apps where the UI is primarily chat. | Web-only. Responsive design in generated templates covers mobile browsers. |
| **Database migrations/ORM** | Every competitor that includes this does it badly. Drizzle vs Prisma vs SQLAlchemy is a holy war. | Use the vector store for AI data. Let users bring their own ORM for app data. |

---

## Feature Dependencies

```
Interactive Init Wizard
  |
  +---> Framework Selection
  |       |
  |       +---> Chat Interface (requires framework)
  |       |       |
  |       |       +---> Streaming Support (enhances chat)
  |       |
  |       +---> API Routes / Backend (requires framework)
  |               |
  |               +---> AI Provider Integration (requires backend)
  |               |       |
  |               |       +---> Provider Abstraction Layer (requires provider integration)
  |               |
  |               +---> RAG Pipeline (requires backend + vector store)
  |               |       |
  |               |       +---> Document Ingestion (requires RAG pipeline)
  |               |       |
  |               |       +---> Vector Store Config (required by RAG pipeline)
  |               |
  |               +---> Agent Workflows (requires provider integration)
  |               |       |
  |               |       +---> Tool Use (requires agent workflows)
  |               |       |
  |               |       +---> MCP Integration (requires agent + tool use)
  |               |
  |               +---> Observability Hooks (requires backend)
  |
  +---> Environment Config (.env generation, always needed)
  |
  +---> Git Init (always last step)

Post-scaffold:
  uipro add [feature] ---> Requires working scaffold as base
```

Key dependency insight: **MCP integration sits at the top of the dependency chain** (requires agent workflows, which require tool use, which requires provider integration). This means MCP must be a later-phase feature despite being a key differentiator.

---

## MVP Recommendation

### Phase 1: Walking skeleton (table stakes)

Prioritize:
1. **Interactive init wizard** -- the entry point, must feel polished
2. **Next.js framework** -- single framework done perfectly beats four done poorly
3. **Streaming chat interface** with shadcn/ui components
4. **Claude provider integration** with `.env` config
5. **Working app on first run** -- the "wow" moment

### Phase 2: AI features (core value)

6. **Ollama/local model support** via provider abstraction
7. **RAG pipeline** with embedded vector store (SQLite-vec)
8. **Document ingestion** (PDF, text, CSV, Markdown)
9. **Python/FastAPI framework** option

### Phase 3: Differentiation

10. **Agent workflows with tool use** -- working example agents
11. **MCP server/client scaffolding** -- first mover advantage
12. **Composable feature selection** (chat + RAG + agent mix-and-match)
13. **React+Vite and Node/Express** framework options

### Phase 4: Power features

14. **`uipro add` command** for incremental features
15. **Observability hooks** (token tracking, cost estimation)
16. **Prompt management system**
17. **Additional vector stores** (Pinecone, Weaviate, pgvector)

### Defer indefinitely:
- **OpenAI/Gemini support**: Add only when users demand it. The provider abstraction makes it easy later.
- **Deployment automation**: Link to guides, don't automate.
- **Auth integration**: Recommend Clerk/Auth.js in README.

---

## Sources

- [create-llama GitHub](https://github.com/run-llama/create-llama) -- PRIMARY: closest competitor for AI app scaffolding
- [LlamaIndex create-llama docs](https://developers.llamaindex.ai/typescript/framework/getting_started/create_llama/)
- [Vercel AI SDK docs](https://ai-sdk.dev/docs/introduction) -- streaming patterns, provider abstraction
- [Vercel AI Templates](https://vercel.com/templates/ai) -- feature baseline for AI apps
- [AI Elements by Vercel](https://github.com/vercel/ai-elements) -- chat UI component patterns
- [project-kickoff](https://github.com/abe238/project-kickoff) -- broadest preset coverage, good feature matrix reference
- [@ainative/ai-kit-cli](https://www.npmjs.com/package/%40ainative%2Fai-kit-cli) -- ecosystem approach (14 packages)
- [AINative Studio AI Kit](https://ainative.studio/ai-kit) -- observability, testing, design system packages
- [mcp-create-tool](https://github.com/agentico-dev/mcp-create-tool) -- MCP scaffolding baseline
- [mcp-cli](https://github.com/philschmid/mcp-cli) -- MCP interaction patterns
- [shadcn-chat](https://github.com/jakobhoeg/shadcn-chat) -- chat UI component patterns (unmaintained, but influential)
- [Agents Kit](https://github.com/morph-data/agents-kit) -- shadcn-compatible LLM UI components
- [Full-Stack AI Agent Template](https://github.com/vstorm-co/full-stack-ai-agent-template) -- multi-framework agent template reference
- [Vercel AI SDK Guide](https://www.guvi.in/blog/vercel-ai-sdk/) -- feature overview
- [Vercel AI SDK Chat Guide](https://dev.to/pockit_tools/vercel-ai-sdk-complete-guide-building-production-ready-ai-chat-apps-with-nextjs-4cp6) -- streaming implementation patterns
