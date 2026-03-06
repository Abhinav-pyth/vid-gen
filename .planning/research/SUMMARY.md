# Project Research Summary

**Project:** UIPro - CLI scaffolding tool for AI-powered full-stack apps
**Domain:** Developer tooling / CLI scaffolder
**Researched:** 2026-03-06
**Confidence:** HIGH

## Executive Summary

UIPro is a CLI scaffolding tool that generates working AI-powered full-stack applications. The competitive landscape includes create-llama (LlamaIndex), Vercel AI SDK templates, and project-kickoff, but none combine multi-framework support with deep AI feature integration (RAG, agents, MCP) in a single CLI. The biggest opportunity is MCP server/client scaffolding -- no competitor does this well -- combined with a Claude-first positioning that differentiates from OpenAI-defaulting tools.

The recommended approach is a **layered composition architecture** (base template + feature overlays + provider adapters), not monolithic per-combination templates. This is the pattern proven by create-t3-app and avoids the #1 failure mode of multi-framework scaffolders: template combinatorial explosion. The CLI itself should use commander + @clack/prompts (the create-vite pattern), with templates containing real, lintable source files assembled by feature installer modules rather than EJS-littered template strings. Generated apps should use the Vercel AI SDK for provider abstraction, with sqlite-vec as the zero-config default vector store.

The key risks are: (1) combinatorial explosion if the composition architecture is not locked in from Phase 1, (2) RAG templates that create false confidence with toy defaults, (3) a leaky provider abstraction that makes "swap Claude for Ollama" a lie, and (4) MCP scaffolding that maps REST patterns instead of designing task-oriented tools. All four are preventable with upfront design decisions documented in the research. Cross-platform support (especially Windows) must be built in from day one, not retrofitted.

## Key Findings

### Recommended Stack

The CLI tool uses a lightweight, proven stack: commander for arg parsing, @clack/prompts for the interactive wizard, picocolors for terminal output, and tsup for TypeScript bundling. Generated apps use the Vercel AI SDK v6 for provider-agnostic AI integration (Claude + Ollama through the same interface), the official MCP TypeScript SDK v1.x, and Zod v4 for schema validation across both MCP and AI structured output.

**Core technologies (CLI itself):**
- **commander v14**: CLI parsing -- dominant framework, 500M+ weekly downloads
- **@clack/prompts v0.11**: Interactive wizard -- modern, cancellation-aware, used by create-vite
- **tsup v8.5**: TypeScript bundling -- stable but sunsetting; migrate to tsdown when it stabilizes
- **EJS v3.1 (minimal use)**: Only for package.json and config files with dynamic values; most templates are static file copies

**Core technologies (generated apps):**
- **Vercel AI SDK v6**: Provider-agnostic AI integration -- 20M+ monthly downloads, handles streaming complexity
- **MCP TypeScript SDK v1.x**: MCP server/client scaffolding -- official Anthropic/Linux Foundation SDK
- **sqlite-vec**: Default embedded vector store -- zero-config, SIMD-accelerated, no Docker needed
- **Zod v4**: Schema validation -- required by both MCP SDK and Vercel AI SDK

### Expected Features

**Must have (table stakes):**
- Interactive init wizard with non-interactive flag support
- Working app on first run ("add API key and go")
- Streaming chat interface with shadcn/ui components
- Framework choice (minimum: Next.js + Python/FastAPI)
- AI provider selection (Claude + Ollama)
- Environment-based config (.env)
- Document/data ingestion for RAG
- Vector store configuration
- Git initialization with sensible .gitignore
- Package manager detection (npm/yarn/pnpm)

**Should have (differentiators):**
- MCP server/client scaffolding -- biggest competitive gap in the market
- AI agent workflows with working tool use examples
- Composable feature selection (chat AND RAG AND agents, not OR)
- Claude-first optimization (long context, tool use, artifacts pattern)
- RAG pipeline with embedded vector store (true zero-config)
- Provider abstraction at the template level

**Defer (v2+):**
- `uipro add` command for post-scaffold feature addition
- Observability hooks and token tracking
- Prompt management system
- OpenAI/Gemini provider support
- Deployment automation
- Auth integration

### Architecture Approach

The architecture uses a **layered composition model**: 4 base framework templates + 16 feature installer modules (4 features x 4 frameworks) + 4 provider adapters + N vector store configs. This produces 4 + 16 + 4 + N maintainable units instead of 4 x 4 x 2 x N monolithic templates. Each feature installer implements a standard interface (`FeatureInstaller`) and returns dependencies, env vars, and scripts. The scaffold engine copies the base template, applies feature installers in dependency order, swaps in the provider adapter, merges all dependencies into a single package.json, and runs post-processors (formatting, git init).

**Major components:**
1. **CLI Shell** -- arg parsing, interactive wizard, input validation
2. **Scaffold Engine** -- orchestrates assembly: base + features + provider + post-processing
3. **Template Registry** -- stores base framework templates as static file trees
4. **Feature Installers** -- 16 modules, each adds one feature to one framework
5. **Provider Adapters** -- swap AI implementation (Claude vs Ollama) via a stable `ai-client` interface
6. **Post-Processors** -- dependency merge, code formatting, .env generation, git init

### Critical Pitfalls

1. **Template combinatorial explosion** -- Use layered composition from Phase 1. Never copy-paste a template to create a variant. If bug fixes touch more than 3 files for one logical change, the architecture is wrong.
2. **Scaffolded RAG creating false confidence** -- Ship paragraph-based chunking with overlap, relevance score thresholds, and "I don't know" fallbacks. Mark customization points clearly in generated code. Test with messy real documents, not curated demos.
3. **Leaky provider abstraction** -- Design the abstraction interface before implementing either provider. Feature templates import from `@/lib/ai-client`, never from provider SDKs directly. Test both providers in CI from day one.
4. **MCP as REST wrapper** -- Design task-oriented tools (`track_order`) not CRUD endpoints. Generate precise tool descriptions with parameter constraints. Use Streamable HTTP transport. Scaffold with sandboxing by default.
5. **Cross-platform failures** -- Use `path.join()` everywhere, `cross-spawn` for subprocesses, test on Windows CI from the first release.

## Implications for Roadmap

Based on research, suggested phase structure:

### Phase 1: CLI Foundation and Scaffold Engine
**Rationale:** Everything depends on the composition architecture being correct. This is pure infrastructure with no template content -- fastest to build and enables testing all subsequent phases. The wizard UX and cross-platform support must be baked in here.
**Delivers:** Working CLI that can scaffold a minimal "hello world" project from a base template. Commander + clack/prompts wizard. Scaffold engine with the layered composition model. Post-processors (dependency merge, git init, .env generation).
**Addresses:** Interactive init wizard, package manager detection, git initialization, environment config
**Avoids:** Combinatorial explosion (composition architecture locked in), cross-platform failures (path.join + cross-spawn from day one), wizard overload (3-4 questions max with smart defaults)

### Phase 2: Next.js Base Template and Chat Feature
**Rationale:** Next.js is the mandatory first framework. Chat with streaming is the simplest AI feature and proves the provider abstraction and feature installer model work end-to-end. This produces the first "wow moment" -- a working AI chat app from a single command.
**Delivers:** Next.js base template, chat feature installer for Next.js, Claude provider adapter, Ollama provider adapter, streaming chat UI with shadcn/ui, working app on first run.
**Uses:** Vercel AI SDK v6, @ai-sdk/anthropic, ai-sdk-ollama, shadcn/ui
**Implements:** Template Registry, Feature Installer interface, Provider Adapter layer
**Avoids:** Leaky provider abstraction (design interface first, implement both providers, test both in CI)

### Phase 3: RAG Pipeline and Vector Store
**Rationale:** RAG depends on the provider layer (needs embeddings) and adds vector store complexity. This is the second core AI feature and delivers the "upload documents, ask questions" workflow that users expect.
**Delivers:** RAG feature installer for Next.js, document ingestion (PDF, text, CSV, Markdown), sqlite-vec integration as zero-config default, Pinecone as optional cloud store, chunking with sensible defaults and overlap.
**Addresses:** Document/data ingestion, vector store configuration, RAG pipeline with embedded store
**Avoids:** RAG false confidence (paragraph-based chunking, relevance thresholds, "I don't know" fallback), vector store setup friction (sqlite-vec default, cloud stores opt-in)

### Phase 4: Agents, MCP, and Tool Use
**Rationale:** Agents and MCP sit at the top of the feature dependency chain (require provider integration, optionally RAG for knowledge). These are UIPro's biggest differentiators and benefit from having the composition architecture proven first. Building them last means the installer pattern is battle-tested.
**Delivers:** Agent feature installer with working tool use examples, MCP server/client scaffolding with task-oriented tools, composable feature selection (users can pick chat + RAG + agents + MCP in any combination).
**Addresses:** MCP server/client scaffolding, AI agent workflows, composable feature selection
**Avoids:** MCP as REST wrapper (task-oriented tool design, precise descriptions, sandboxing), streaming complexity across frameworks

### Phase 5: Multi-Framework Expansion
**Rationale:** Once the composition model is proven with Next.js, expand to Python/FastAPI, React+Vite, and Node/Express. Each new framework requires a base template + feature installers for each feature. This is additive work, not architectural.
**Delivers:** FastAPI base template + feature installers, React+Vite base template + feature installers, Express base template + feature installers. Full 4x4 framework-feature matrix.
**Addresses:** Multi-framework support, Python/FastAPI option
**Avoids:** Cross-language template anti-pattern (separate template trees per language, accept the duplication)

### Phase 6: Power Features and Polish
**Rationale:** These features add significant value but are not required for a compelling v1. They can be added incrementally once the core is stable.
**Delivers:** `uipro add` command for post-scaffold feature addition, observability hooks (token tracking, cost estimation), prompt management system, additional vector stores (Weaviate, pgvector), `uipro doctor` command for health checks.
**Addresses:** Incremental feature addition, observability, prompt management

### Phase Ordering Rationale

- **Composition architecture first (Phase 1)** because retrofitting it is a rewrite. Every research source agrees on this.
- **Next.js + Chat before RAG** because chat is simpler (request/response streaming) and proves the provider abstraction works without vector store complexity.
- **RAG before Agents/MCP** because agents optionally depend on RAG for knowledge retrieval, and the vector store layer must be stable.
- **MCP last among AI features** because it sits at the top of the dependency chain and is the least standardized -- it benefits most from a mature architecture.
- **Multi-framework after all features** because adding a framework is additive (1 base + 4 installers) while adding a feature is multiplicative if frameworks already exist.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 3 (RAG):** sqlite-vec Node.js bindings may have rough edges. Chunking strategy selection and document parsing (especially PDF tables/images) need implementation-time research. Confidence on sqlite-vec is MEDIUM.
- **Phase 4 (Agents/MCP):** MCP is an emerging standard still evolving. Tool design patterns for scaffolded servers need careful design. Security model for generated MCP servers needs validation. MCP SDK v2 may land during development.
- **Phase 5 (Multi-Framework):** FastAPI template stack version pinning needs validation. React+Vite split architecture (monorepo with web/ + api/) needs design decisions.

Phases with standard patterns (skip research-phase):
- **Phase 1 (CLI Foundation):** commander + clack/prompts is the established 2025-2026 pattern. create-vite uses this exact stack. Well-documented.
- **Phase 2 (Next.js + Chat):** Vercel AI SDK streaming patterns are thoroughly documented. shadcn/ui chat components exist. Standard territory.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All CLI dependencies are industry-standard with massive adoption. Vercel AI SDK v6 is well-documented. Only tsup (sunsetting) and sqlite-vec (Node.js bindings) have minor concerns. |
| Features | HIGH | Competitive landscape well-mapped across 6+ tools. Table stakes are clear. Differentiators (MCP, composable features) are validated gaps in the market. |
| Architecture | HIGH | Layered composition pattern proven by create-t3-app. Installer module interface is well-defined. Build order follows clear dependency chain. |
| Pitfalls | HIGH | 11 pitfalls identified across 3 severity levels with concrete prevention strategies. Top pitfalls (combinatorial explosion, RAG false confidence, leaky abstraction) are extensively documented in multiple sources. |

**Overall confidence:** HIGH

### Gaps to Address

- **sqlite-vec Node.js integration quality:** MEDIUM confidence. Need to validate native extension installation across platforms (especially Windows) during Phase 3 implementation. Have Pinecone as fallback default if sqlite-vec proves problematic.
- **tsup sunsetting timeline:** tsup works today but is officially sunsetting. tsdown (successor) is at v0.11 with Rolldown still in beta. Need to monitor and plan migration. Not blocking but worth tracking.
- **MCP SDK v2 timeline:** Using v1.x (stable). v2 is pre-alpha, expected stable Q1 2026. May need to migrate mid-project if v2 ships and the ecosystem moves. Design MCP installer to be adaptable.
- **Python template dependency versions:** FastAPI, LangChain, and Anthropic Python SDK version pinning needs validation at implementation time. MEDIUM confidence.
- **Composable feature interactions:** The 4-feature combinatorial space (chat, RAG, agents, MCP) has 15 possible combinations. Not all interactions are well-documented. Need integration testing for feature combinations during Phase 4.

## Sources

### Primary (HIGH confidence)
- [create-t3-app](https://github.com/t3-oss/create-t3-app) -- file-copy composition pattern, installer module architecture
- [Vercel AI SDK v6](https://vercel.com/blog/ai-sdk-6) -- provider abstraction, streaming patterns, three-layer architecture
- [commander.js](https://www.npmjs.com/package/commander) -- CLI framework selection
- [@clack/prompts](https://tessl.io/registry/tessl/npm-clack--prompts/0.11.0/) -- interactive wizard patterns
- [MCP TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk) -- MCP server/client patterns
- [create-llama](https://github.com/run-llama/create-llama) -- closest competitor, feature baseline
- [MCP Best Practices (Philipp Schmid)](https://www.philschmid.de/mcp-best-practices) -- task-oriented tool design

### Secondary (MEDIUM confidence)
- [Peezy CLI](https://github.com/Sehnya/peezy-cli) -- embedded templates, offline-first scaffolding
- [Blueprint scaffolder](https://dev.to/dhanush0x96c/blueprint-universal-project-scaffolding-that-actually-scales-ebc) -- composable template architecture
- [sqlite-vec](https://dev.to/aairom/embedded-intelligence-how-sqlite-vec-delivers-fast-local-vector-search-for-ai-3dpb) -- embedded vector store capabilities
- [AI Elements by Vercel](https://github.com/vercel/ai-elements) -- chat UI component patterns
- [project-kickoff](https://github.com/abe238/project-kickoff) -- multi-framework scaffolding reference
- [23 RAG Pitfalls](https://www.nb-data.com/p/23-rag-pitfalls-and-how-to-fix-them) -- RAG failure catalog

### Tertiary (LOW confidence)
- [create-fullstack](https://github.com/jchen42703/create-fullstack) -- plugin/augmentor approach (small project)
- [ScaffAI](https://github.com/sbusso/scaffai) -- AI-driven snippet composition (experimental)
- [SKA scaffolder](https://github.com/gchiesa/ska) -- upstream template update pattern (niche)

---
*Research completed: 2026-03-06*
*Ready for roadmap: yes*
