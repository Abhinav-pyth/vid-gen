# Technology Stack

**Project:** UIPro - CLI scaffolding tool for AI-powered full-stack apps
**Researched:** 2026-03-06

## Recommended Stack

### CLI Framework & UX

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| commander | ^14.0.3 | Command/subcommand parsing, argument handling | 500M+ weekly downloads, dominant CLI framework. Stable, well-documented, supports both CJS and ESM. v15 (ESM-only) drops May 2026 -- too early to adopt. |
| @clack/prompts | ^0.11.0 | Interactive wizard (select, confirm, text, spinner) | Modern replacement for Inquirer.js. Beautiful defaults, cancellation detection via `isCancel()`, built-in spinner, `group()` for prompt orchestration. Used by create-vite itself. |
| picocolors | ^1.1.1 | Terminal color output | 14x smaller and 2x faster than Chalk. Zero dependencies. Industry standard -- used by PostCSS, Vite, Browserslist. |

**Confidence: HIGH** -- commander + @clack/prompts is the established 2025-2026 pattern. create-vite uses this exact combination.

### Build & Distribution

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| tsup | ^8.5.1 | TypeScript bundling to CJS+ESM | Still the pragmatic choice despite sunsetting. 4M weekly downloads, 2300+ dependents, zero-config. tsdown (successor) is promising but at v0.11 with Rolldown still in beta -- too early for a production CLI tool. Revisit in 6 months. |
| TypeScript | ^5.7 | Type safety, DX | Non-negotiable for a developer tool. Target ES2022, Node 18+. |
| vitest | ^3.0 | Unit and integration testing | Fast, TypeScript-native, compatible with the ecosystem. |

**Confidence: HIGH** for TypeScript and vitest. **MEDIUM** for tsup -- it works but is sunsetting. Migration path to tsdown exists (`npx tsdown migrate`) when ready.

### Template System (How UIPro generates projects)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Static file copying + EJS | ejs ^3.1 | Template rendering with conditional sections | Hybrid approach: templates are real, testable project directories with `.ejs` extensions for files needing dynamic content (package.json, config files, feature toggles). EJS chosen over Handlebars because `<% if (features.rag) %>` reads naturally in code files. |
| fs-extra | ^11.2 | Cross-platform file operations | Reliable recursive copy, mkdirp, JSON read/write. Battle-tested on Windows/macOS/Linux. |
| cross-spawn | ^7.0 | Cross-platform process spawning | Required for running `npm install`, `git init` etc. in generated projects. Windows compatibility. |

**Confidence: HIGH** -- This is the create-vite pattern (static dirs + minimal templating). Avoids the complexity of Plop/Yeoman while supporting conditional features.

**Template architecture decision:** Use static template directories per framework (e.g., `templates/nextjs/`, `templates/vite-react/`), with EJS only for files that vary by user choices (package.json, env files, feature-specific imports). Do NOT template every file -- most files are identical regardless of options.

### AI SDKs (Used in generated app templates, not in the CLI itself)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| ai (Vercel AI SDK) | ^6.0 | Provider-agnostic AI integration in generated apps | 20M+ monthly downloads. Provider-agnostic: swap Claude/OpenAI/Ollama by changing a model string. Built-in streaming, tool calling, structured output, MCP support. Perfect for scaffolded apps because users can switch providers without template changes. |
| @ai-sdk/anthropic | ^6.0 | Claude provider for Vercel AI SDK | Official Anthropic provider. First-class streaming, tool use, vision support. |
| ai-sdk-ollama | ^3.8 | Ollama provider for Vercel AI SDK | Community provider with enhanced tool calling and JSON repair. Enables local model support through the same Vercel AI SDK interface. |

**Confidence: HIGH** -- The Vercel AI SDK is the clear winner for scaffolded apps. It provides the provider abstraction UIPro needs (Claude + local models without template duplication) and handles streaming complexity that would otherwise require significant boilerplate.

**Why NOT @anthropic-ai/sdk directly:** It locks users to Anthropic. The Vercel AI SDK wraps it with a provider-agnostic interface, which is exactly what a multi-provider scaffolder needs. The direct SDK is still useful for advanced Anthropic-specific features, but the scaffolded apps should default to the abstraction layer.

**Why NOT LangChain.js:** Heavier, more complex, Python-first mindset. For the scaffolded app's initial RAG and chat features, Vercel AI SDK is sufficient. LangChain adds value for complex multi-step agent orchestration, but that's over-engineering for a scaffolded starter app. Users can add LangChain later if needed.

### MCP Integration (Used in generated app templates)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| @modelcontextprotocol/server | ^1.x | MCP server scaffolding in generated apps | Official SDK from Anthropic (now Linux Foundation). 97M+ monthly downloads across the ecosystem. Requires Zod v4 as peer dep. Use v1.x (stable) -- v2 is pre-alpha, expected stable Q1 2026. |
| @modelcontextprotocol/client | ^1.x | MCP client integration in generated apps | Pairs with server package. Supports stdio and Streamable HTTP transports. |
| zod | ^4.0 | Schema validation for MCP tools and AI structured output | Required peer dep for MCP SDK. Also used by Vercel AI SDK for structured output. Single schema library across the stack. |

**Confidence: HIGH** -- MCP is the emerging standard with massive adoption (13,000+ GitHub servers, adopted by OpenAI, Google, Microsoft). The official TypeScript SDK is the only serious option.

### Vector Stores (Configurable in generated apps)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| sqlite-vec | latest | Default embedded vector store | Zero-config, SIMD-accelerated, works offline. Perfect for "add API key and go" -- no Docker, no cloud service needed. Supports float32/int8/bit vectors with cosine/L2/L1 distance. |
| @pinecone-database/pinecone | latest | Cloud vector store option | Industry-standard managed vector DB for production. Include as an optional choice during `uipro init`. |
| chromadb | latest | Self-hosted vector store option | Popular open-source option, Python-native but has JS client. Good middle ground between embedded and cloud. |

**Confidence: MEDIUM** -- sqlite-vec as default is a strong architectural choice (zero-config, offline-first) but the Node.js bindings may have rough edges. Need to validate sqlite-vec Node.js integration during implementation. Pinecone and Chroma are well-established.

**Default recommendation:** sqlite-vec for dev/prototype, with Pinecone/Chroma as production upgrades selectable during init.

### Python/FastAPI Template Stack (Generated apps only)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| fastapi | ^0.115 | Python web framework | De facto standard for Python AI APIs. Async-first, auto-generated OpenAPI docs. |
| anthropic (Python SDK) | latest | Claude API access | Official Python SDK from Anthropic. |
| langchain | latest | RAG pipeline orchestration (Python templates) | LangChain is more natural in Python than JS. Mature RAG pipeline with document loaders, splitters, and vector store integrations. |
| uvicorn | latest | ASGI server | Standard FastAPI deployment. |

**Confidence: MEDIUM** -- Python template stack is well-established but version pinning requires validation at implementation time.

### Node/Express Template Stack (Generated apps only)

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| express | ^5.0 | Node.js web framework | Express 5 is stable as of 2025. Ubiquitous, well-understood. |
| ai (Vercel AI SDK) | ^6.0 | AI integration | Same SDK as Next.js templates -- consistent DX across frameworks. |
| cors | latest | CORS middleware | Required for API-only backends. |

**Confidence: HIGH** -- Express 5 + Vercel AI SDK is straightforward.

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| CLI framework | commander | oclif | Oclif is enterprise-grade (Salesforce CLI, Heroku CLI) but over-engineered for a scaffolder. Plugin system adds complexity we don't need. |
| CLI framework | commander | yargs | Yargs is flexible but less ergonomic for subcommand-based CLIs. Commander's chainable API is cleaner. |
| Interactive prompts | @clack/prompts | inquirer | Inquirer is the legacy choice. Clack has better defaults, modern API, cancellation handling, and is used by Vite/SvelteKit tooling. |
| Terminal colors | picocolors | chalk | Chalk v5 is ESM-only (breaking for some toolchains) and 14x larger. picocolors does everything we need. |
| AI SDK (templates) | Vercel AI SDK | @anthropic-ai/sdk | Direct Anthropic SDK locks users to one provider. Vercel AI SDK's provider abstraction is the core value prop for a multi-provider scaffolder. |
| AI SDK (templates) | Vercel AI SDK | LangChain.js | LangChain adds complexity and bundle size. For scaffolded starter apps, Vercel AI SDK provides sufficient RAG/chat/agent primitives. LangChain is better suited for complex backend orchestration, not starter templates. |
| Template engine | EJS (minimal) | Handlebars/Plop | Handlebars is logic-less by design -- we need conditional logic for feature toggling. EJS allows `<% if %>` blocks naturally. Plop adds a framework layer we don't need. |
| Template engine | EJS (minimal) | degit/giget | Git-based template downloading requires network and published repos. Bundled templates are more reliable and work offline. |
| Build tool | tsup | tsdown | tsdown is the future (Rolldown-powered, faster) but at v0.11 with beta underlying engine. tsup is stable, proven, and has a clear migration path when tsdown stabilizes. |
| Build tool | tsup | unbuild | unbuild is excellent for the UnJS ecosystem but tsup has 20x more weekly downloads and better community support for CLI tools. |
| Vector store | sqlite-vec | Zvec | Zvec (Alibaba, Feb 2026) is promising ("SQLite of vector databases") but too new. sqlite-vec is more established with broader language support. |

## Full Dependency List

### CLI Tool (uipro package itself)

```bash
# Core
npm install commander @clack/prompts picocolors ejs fs-extra cross-spawn

# Dev dependencies
npm install -D typescript tsup vitest @types/node @types/ejs @types/fs-extra
```

### Generated App Dependencies (installed in scaffolded projects)

```bash
# Next.js + AI template
npm install ai @ai-sdk/anthropic zod
npm install -D typescript @types/node

# Next.js + AI + RAG template (adds vector store)
npm install ai @ai-sdk/anthropic zod sqlite-vec better-sqlite3
# OR for cloud: @pinecone-database/pinecone

# Next.js + MCP template (adds MCP server/client)
npm install @modelcontextprotocol/server @modelcontextprotocol/client zod

# Ollama local model support (alternative to Anthropic)
npm install ai-sdk-ollama
```

## Version Pinning Strategy

For the CLI tool itself: use `^` (caret) ranges -- we want patch/minor updates.

For generated app templates: pin exact versions in template package.json files. When UIPro updates, bump template dependency versions. This ensures scaffolded apps are reproducible.

## Node.js Version Requirements

- **UIPro CLI:** Node.js >= 18.0.0 (covers LTS 18, 20, 22)
- **Generated apps:** Node.js >= 18.0.0 (same baseline)
- Check with `engines` field in package.json

## Sources

- [commander.js v14.0.3](https://www.npmjs.com/package/commander) -- npm
- [@clack/prompts v0.11.0](https://tessl.io/registry/tessl/npm-clack--prompts/0.11.0/) -- registry
- [picocolors v1.1.1](https://github.com/alexeyraspopov/picocolors) -- GitHub
- [Vercel AI SDK v6](https://vercel.com/blog/ai-sdk-6) -- Vercel blog
- [ai npm package](https://github.com/vercel/ai) -- GitHub (22.3k stars)
- [@anthropic-ai/sdk v0.78.0](https://www.npmjs.com/package/@anthropic-ai/sdk) -- npm
- [MCP TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk) -- GitHub
- [MCP ecosystem stats](https://www.ekamoira.com/blog/what-is-model-context-protocol-mcp-connecting-ai-to-data) -- 97M+ downloads
- [sqlite-vec overview](https://dev.to/aairom/embedded-intelligence-how-sqlite-vec-delivers-fast-local-vector-search-for-ai-3dpb) -- Dev.to
- [tsup v8.5.1](https://www.npmjs.com/package/tsup) -- npm (sunsetting notice)
- [tsdown v0.11](https://tsdown.dev/guide/getting-started) -- official docs
- [LangChain vs Vercel AI SDK comparison](https://strapi.io/blog/langchain-vs-vercel-ai-sdk-vs-openai-sdk-comparison-guide) -- Strapi
- [create-vite architecture](https://www.npmjs.com/package/create-vite?activeTab=code) -- npm
- [Ollama JS SDK](https://github.com/ollama/ollama-js) -- GitHub
- [ai-sdk-ollama](https://www.npmjs.com/package/ai-sdk-ollama) -- npm
