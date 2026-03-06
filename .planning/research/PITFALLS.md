# Domain Pitfalls

**Domain:** CLI scaffolding tool for AI-powered full-stack apps (UIPro)
**Researched:** 2026-03-06

## Critical Pitfalls

Mistakes that cause architectural rewrites or project failure.

---

### Pitfall 1: Template Combinatorial Explosion

**What goes wrong:** Supporting N frameworks x M AI providers x P features x Q vector stores means maintaining N*M*P*Q distinct template variants. With UIPro's scope (4 frameworks, 2 AI providers, 4 features, 3+ vector stores), this is 96+ template combinations. Each bug fix or upgrade must be applied across all variants.

**Why it happens:** Teams start with copy-paste templates per combination because it is the simplest initial approach. By the time they realize the maintenance burden, the architecture is locked in.

**Consequences:** Template drift (some combos work, others silently break), exponential CI time, contributor burnout, features only getting added to "popular" combos, and ultimately abandoned combinations.

**Prevention:**
- Use composable template fragments, not monolithic per-combination templates. Adopt a layering strategy: base template + framework layer + feature layer + provider layer.
- Study Blueprint's "recursive feature composition" pattern where features are modules that compose into a final output, not static file trees.
- Consider a code generation approach (EJS/Handlebars with conditionals) over a file-copy approach. Each template file handles its own variation via conditionals rather than existing as N separate copies.
- Alternatively, adopt ScaffAI-style snippet composition where small, testable code blocks are assembled programmatically.

**Detection:** Count template files. If the number grows faster than linearly with new features, you have this problem. If a bug fix requires touching more than 3 files for a single logical change, you have this problem.

**Phase relevance:** Must be solved in Phase 1 (core architecture). Retrofitting composition onto a copy-paste template system is effectively a rewrite.

**Confidence:** HIGH -- this is the #1 documented failure mode of multi-framework scaffolders. Yeoman's decline is partly attributable to this pattern.

---

### Pitfall 2: Scaffolded RAG Apps That Create False Confidence

**What goes wrong:** The scaffolded RAG pipeline works perfectly in demos (small PDF, simple questions) but fails badly with real data. Users blame UIPro when their scaffolded app hallucinates, retrieves irrelevant chunks, or chokes on tables/images.

**Why it happens:** Scaffolders ship toy RAG setups: fixed-size chunking (every 500 tokens), no overlap, generic prompts, no retrieval quality checks. Google Research found that when retrieved context is flawed, LLMs hallucinate more confidently than with zero context.

**Consequences:** User trust collapse. The "just add an API key and go" promise backfires when the app produces confidently wrong answers. Users conclude UIPro templates are low quality.

**Prevention:**
- Ship sensible defaults: paragraph-based chunking with overlap, not fixed-size splits.
- Include a retrieval quality indicator (relevance score threshold) so the app says "I don't have enough information" rather than hallucinating.
- Add clear comments in generated code marking where users should customize (chunking strategy, prompt templates, retrieval parameters).
- Include a simple evaluation script that tests retrieval quality against a sample document.
- Document the gap between scaffolded prototype and production RAG prominently in generated README.

**Detection:** If your demo only works with a specific PDF you picked, you have this problem. Test with messy real-world documents (tables, multi-column layouts, scanned text).

**Phase relevance:** Phase where RAG feature is built. The default chunking/retrieval strategy must be designed, not just copied from a tutorial.

**Confidence:** HIGH -- extensively documented across multiple RAG practitioner sources.

---

### Pitfall 3: Leaky Provider Abstraction

**What goes wrong:** The AI provider abstraction (Claude vs local models) leaks implementation details, making it impossible to truly swap providers without code changes. Provider-specific features (Claude's tool_use format, Ollama's API quirks, streaming differences) bleed through the abstraction.

**Why it happens:** Teams design the abstraction around one provider first (usually the one they know best), then shoehorn the second provider in. The abstraction reflects Provider A's mental model, not a genuinely neutral interface.

**Consequences:** Adding a third provider later requires refactoring the abstraction layer. Provider-specific bugs appear only in certain combinations. The "swap providers" promise in marketing cannot be delivered.

**Prevention:**
- Study Vercel AI SDK's three-layer architecture: Provider Layer (model adapters) / Core Layer (streamText, generateText) / Framework Layer (useChat, useCompletion). This separation is battle-tested across 25+ providers.
- Design the abstraction interface BEFORE implementing either provider. Write the consumer code first, then implement adapters.
- Test both providers in CI from day one, not "we'll add Ollama tests later."
- Accept that some provider-specific features won't be abstractable. Expose them through an escape hatch rather than polluting the common interface.

**Detection:** If your provider interface has `if (provider === 'claude')` branches, the abstraction is leaking. If adding Ollama support requires changes outside the Ollama adapter file, the abstraction is leaking.

**Phase relevance:** Must be designed in the phase that introduces AI provider support. Cannot be easily retrofitted.

**Confidence:** HIGH -- Vercel AI SDK's entire architecture exists because this problem is so common.

---

### Pitfall 4: MCP Scaffolding as REST Wrapper

**What goes wrong:** The MCP server/client scaffolding exposes raw CRUD operations as tools (e.g., `get_user`, `list_orders`, `update_record`), forcing AI agents into multi-step chains for simple tasks. The generated MCP server lacks proper error handling, tool descriptions, and security boundaries.

**Why it happens:** Developers map their REST API mental model onto MCP. MCP looks like "just another API" at first glance, but it is a UI for AI agents -- different design principles apply entirely.

**Consequences:** Agents pick wrong tools, hallucinate parameters, loop excessively, and burn tokens. Security vulnerabilities: 33% of MCP servers allow unrestricted network access; tool poisoning attacks are documented. Users' scaffolded MCP servers become security liabilities.

**Prevention:**
- Design task-oriented tools (`track_order(order_id)`) not REST-mapped tools (`GET /users`, `GET /orders`, `GET /shipments`).
- Generate precise tool descriptions with parameter types, constraints, and usage examples -- LLMs infer tool purpose purely from metadata.
- Use Streamable HTTP transport (not deprecated SSE) per MCP spec 2025-03-26.
- Include input validation and structured error responses in generated MCP servers.
- Scaffold with sandboxing and restricted network access by default.
- Return filtered, summarized data from tools -- never dump raw database results into agent context.

**Detection:** If your scaffolded MCP server's tool list looks like a REST API endpoint list, redesign. If tool descriptions are one-liners without parameter documentation, agents will misuse them.

**Phase relevance:** Phase where MCP support is added. The tool design patterns must be correct from the start since users will build on top of the generated structure.

**Confidence:** HIGH -- well-documented by Philipp Schmid and multiple MCP practitioners.

---

## Moderate Pitfalls

---

### Pitfall 5: Cross-Platform Path and Shell Failures

**What goes wrong:** CLI works on the developer's Mac but breaks on Windows. Path separators, shell differences (bash vs PowerShell vs CMD), line endings, and npm global install paths all differ across platforms. Spawning child processes (e.g., `npm install` in the scaffolded directory) fails silently or with cryptic errors on Windows.

**Prevention:**
- Use `path.join()` and `path.resolve()` everywhere -- never concatenate path strings.
- Use `cross-spawn` instead of `child_process.spawn` for subprocess execution.
- Test on Windows in CI from the very first release. Windows is where most path bugs hide.
- Use `os.homedir()` for user directories, never hardcode `~` or `$HOME`.
- Handle both `\r\n` and `\n` line endings in template files.

**Detection:** Run the full test suite on Windows CI. If you only have macOS/Linux CI, you are shipping untested code to a significant portion of your user base.

**Phase relevance:** Phase 1 (CLI foundation). Baking in cross-platform support from the start is far easier than retrofitting.

**Confidence:** HIGH -- the #1 cross-platform Node.js CLI issue, extensively documented.

---

### Pitfall 6: "Works After Scaffold" Bit Rot

**What goes wrong:** The scaffolded app works on the day it is generated but breaks weeks later as dependencies release new versions. Pinned dependency versions help short-term but create a different problem: scaffolded apps ship with known vulnerabilities months after the template was last updated.

**Prevention:**
- Pin major versions, allow patch updates (e.g., `^1.2.3` not `1.2.3`).
- Run automated "scaffold and boot" tests in CI weekly against latest dependency versions.
- Include a `uipro doctor` command that validates the generated project's health (checks dependency compatibility, API key validity, vector store connectivity).
- Version your templates and include a generated `.uipro-version` file so you can warn users when their scaffold is outdated.

**Detection:** If your last "scaffold from scratch and run" test was more than 2 weeks ago, assume something is broken. AI SDK libraries and framework versions move fast.

**Phase relevance:** Phase where CI/testing infrastructure is built. Must be automated, not manual.

**Confidence:** MEDIUM -- inferred from Yeoman's decline and general dependency management patterns. create-t3-app's active maintenance is a counter-example of doing this well.

---

### Pitfall 7: Vector Store Abstraction That Blocks Getting Started

**What goes wrong:** Making the vector store configurable (SQLite-vec, Pinecone, Weaviate) sounds good but creates three problems: (1) each store has different setup requirements (Pinecone needs an API key and cloud account, SQLite-vec needs native extensions), (2) the abstraction layer adds complexity the user sees immediately, (3) testing all combinations multiplies CI burden.

**Prevention:**
- Make SQLite-vec the default zero-config option that works immediately with no accounts or API keys. This aligns with "add API key and go."
- Pinecone/Weaviate should be opt-in flags, not equal-weight choices in the wizard. The wizard should default to "embedded (no setup required)" and only show cloud options if the user explicitly asks.
- Document SQLite-vec's limitations clearly: brute-force search, good for thousands of vectors, not millions.
- Design the vector store interface around the three operations that matter: `store(chunks, embeddings)`, `search(query_embedding, k)`, `delete(doc_id)`. Keep it minimal.

**Detection:** If a new user must create a Pinecone account before seeing their app work, the zero-config promise is broken.

**Phase relevance:** Phase where RAG/vector store support is implemented.

**Confidence:** MEDIUM -- based on SQLite-vec documentation and general scaffolding UX principles.

---

### Pitfall 8: Wizard Decision Overload

**What goes wrong:** The interactive init wizard asks too many questions. Users face 8+ choices (framework, AI provider, features, vector store, styling, package manager, TypeScript/JavaScript, etc.) before seeing any output. Analysis paralysis sets in. Users who just want to try UIPro abandon the wizard.

**Prevention:**
- Offer a `uipro init --defaults` or `uipro init --quick` that scaffolds a fully working app with zero questions (Next.js + Claude + SQLite-vec + all features).
- Group wizard questions into 2 phases: essential (framework, AI provider) and optional (vector store, features). Default the optional ones.
- Support `uipro init --preset fullstack-nextjs` style presets for common combinations.
- Limit wizard to 3-4 questions maximum for the default flow.

**Detection:** Time how long it takes from `uipro init` to a running app. If it is more than 90 seconds of questions, trim the wizard.

**Phase relevance:** Phase 1 (CLI/wizard design).

**Confidence:** MEDIUM -- derived from create-t3-app's design philosophy ("Solve Problems" = don't overwhelm with choices) and general CLI UX patterns.

---

## Minor Pitfalls

---

### Pitfall 9: Streaming Response Complexity

**What goes wrong:** AI chat streaming works differently across frameworks (Next.js Server Actions vs Express SSE vs FastAPI StreamingResponse). The scaffolded streaming code is the most complex part of the generated app and the first thing that breaks when users modify it.

**Prevention:**
- Use well-established streaming patterns per framework rather than custom implementations.
- For Next.js: leverage Vercel AI SDK's `useChat` hook and `streamText` server function.
- For Express/FastAPI: use proven SSE or WebSocket patterns with clear error handling.
- Include comments explaining the streaming flow in generated code.
- Generate a non-streaming fallback that users can switch to if streaming causes issues.

**Phase relevance:** Phase where chat feature is implemented.

**Confidence:** MEDIUM.

---

### Pitfall 10: Template Testing is an Afterthought

**What goes wrong:** The CLI itself is well-tested, but nobody tests that the generated output actually works. Template syntax errors, missing imports, wrong dependency versions -- these only surface when a user runs `uipro init` and tries to boot the result.

**Prevention:**
- Implement "scaffold and boot" integration tests: for each supported combination, run `uipro init`, then `npm install && npm run dev`, and verify the app starts.
- Use snapshot testing for generated file contents to catch unintended changes.
- Run these tests in CI on every PR that touches templates.
- Start with the most popular combination (Next.js + Claude) and expand coverage.

**Detection:** If your test suite does not include a single test that runs the generated app, you have zero confidence in the user experience.

**Phase relevance:** Must be established when the first template is created and maintained throughout.

**Confidence:** HIGH -- scaffold-cli and other tools explicitly solved this with snapshot testing.

---

### Pitfall 11: Ignoring the "Day 2" Problem

**What goes wrong:** Scaffolding is a one-time event. After generation, the user's code diverges from the template. When UIPro ships template improvements or bug fixes, there is no upgrade path. Users are stuck on whatever version they scaffolded, and there is no `uipro upgrade` command.

**Prevention:**
- For v1, accept this limitation explicitly. Document that scaffolding is a starting point, not a maintained dependency.
- Design generated code to be self-contained and human-readable so users can maintain it themselves.
- In later versions, consider SKA-style "update from upstream blueprint" functionality.
- Avoid hiding critical logic in a UIPro runtime library that the generated app depends on -- this creates a hidden ongoing dependency.

**Detection:** If your generated `package.json` includes a `uipro-runtime` dependency, you have created a day-2 problem disguised as a scaffolding tool.

**Phase relevance:** Architectural decision in Phase 1. Choosing "scaffold and detach" vs "scaffold and maintain" affects everything.

**Confidence:** MEDIUM -- SKA and Scafflater both exist specifically to solve this problem.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|---|---|---|
| CLI foundation / wizard | Cross-platform failures, wizard overload | Use path.join everywhere, cross-spawn, test on Windows CI. Limit wizard to 3-4 questions with smart defaults. |
| Template architecture | Combinatorial explosion | Design composable layers from day 1. Never copy-paste a template to create a variant. |
| AI provider integration | Leaky abstraction | Design interface before implementing either provider. Test both in CI. Study Vercel AI SDK's three-layer pattern. |
| Chat / streaming | Framework-specific streaming complexity | Use proven patterns (Vercel AI SDK for Next.js, standard SSE for Express). Include non-streaming fallback. |
| RAG pipeline | False confidence from toy defaults | Ship sensible chunking defaults, relevance thresholds, and clear "customize here" markers. |
| Vector store | Setup friction breaking zero-config promise | Default to SQLite-vec (zero setup). Make cloud stores opt-in, not equal-weight choices. |
| MCP scaffolding | REST-wrapper anti-pattern, security gaps | Design task-oriented tools, precise descriptions, sandboxed defaults. Use Streamable HTTP transport. |
| Testing / CI | Untested generated output | Scaffold-and-boot integration tests from day 1. Snapshot test generated files. |
| Post-scaffold lifecycle | No upgrade path, bit rot | Accept scaffold-and-detach for v1. Avoid hidden runtime dependencies. Weekly CI tests for dependency freshness. |

## Sources

- [Blueprint -- Universal Project Scaffolding That Actually Scales](https://dev.to/dhanush0x96c/blueprint-universal-project-scaffolding-that-actually-scales-ebc) -- Composable template architecture
- [Trabuco CLI (Arian Lopez)](https://medium.com/@arian.lopezc/i-built-a-cli-that-generates-production-ready-java-projects-in-seconds-heres-why-fc8d3550f628) -- Consistency over AI-generated variation
- [ScaffAI](https://github.com/sbusso/scaffai) -- AI-driven snippet composition approach
- [Yeoman generator-webapp discussion](https://github.com/yeoman/generator-webapp/issues/790) -- Cautionary tale of scaffolder decline
- [create-t3-app](https://www.npmjs.com/package/create-t3-app) -- Opinionated defaults done right
- [Stop Building Toy RAGs](https://medium.com/@vpsingh016/stop-building-toy-rags-a-guide-to-scalable-production-ready-architecture-cb3b33ea9d08) -- RAG scaffolding false confidence
- [23 RAG Pitfalls](https://www.nb-data.com/p/23-rag-pitfalls-and-how-to-fix-them) -- Comprehensive RAG failure catalog
- [RAG Integration Pitfalls (Radency)](https://www.radency.com/post/the-challenges-of-rag-in-production-and-ways-to-address-them) -- Demo-to-production gap
- [MCP Best Practices (Philipp Schmid)](https://www.philschmid.de/mcp-best-practices) -- Task-oriented tool design
- [MCP Common Challenges](https://dev.to/nishantbijani/common-challenges-in-mcp-server-development-and-how-to-solve-them-35ne) -- Tool description failures
- [Production-Ready MCP Servers](https://www.mkweb.dev/blog/production-ready-mcp-servers) -- Transport and error handling
- [MCP Security Nightmare](https://medium.com/@candemir13/your-mcp-setup-is-a-security-nightmare-heres-the-fix-76ae27c210e4) -- Security vulnerabilities in MCP
- [Vercel AI SDK Architecture](https://learnwebcraft.com/learn/ai/vercel-ai-sdk-advanced-guide) -- Three-layer provider abstraction
- [Cross-Platform Node.js CLIs](https://www.grizzlypeaksoftware.com/library/cross-platform-clis-with-nodejs-ilyjtf8j) -- Path and shell pitfalls
- [SQLite-vec](https://dev.to/zrcic/sqlite-as-a-vector-database-yes-really-4cm4) -- Embedded vector store limitations
- [SKA scaffolder](https://github.com/gchiesa/ska) -- Upstream template update pattern
- [Scafflater](https://github.com/scafflater/scafflater) -- Composable template maintenance
