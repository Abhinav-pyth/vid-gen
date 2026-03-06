# Architecture Patterns

**Domain:** CLI scaffolding tool for AI-powered full-stack apps (multi-framework, multi-feature)
**Researched:** 2026-03-06

## Recommended Architecture

UIPro should use a **layered composition architecture** with three core layers: CLI Shell, Template Engine, and Template Registry. The key insight from studying create-t3-app, Peezy CLI, and similar tools is that the most successful scaffolders use **file-copy composition with per-installer modules** rather than templating engines like EJS/Handlebars. Templates should be real, runnable code -- not template strings littered with conditionals.

The central design challenge is the **combinatorial explosion problem**: 4 frameworks x 4 features x 2 AI providers x N vector stores = hundreds of potential combinations. The architecture must tame this without maintaining hundreds of distinct template trees.

```
+------------------+
|   CLI Shell      |  inquirer/prompts, arg parsing, validation
+--------+---------+
         |
         v
+------------------+
|  Scaffold Engine |  orchestrates assembly: base + features + provider
+--------+---------+
         |
    +----+----+
    |         |
    v         v
+--------+ +------------------+
|Template| |Feature Installers|
|Registry| |(per feature x    |
|(base   | | per framework)   |
| stacks)| +------------------+
+--------+
         |
         v
+------------------+
|  Post-Processors |  dependency merge, format, git init
+------------------+
```

### The Composition Model (Not Combinatorial Templates)

Instead of maintaining one template per combination, use a **base + layer** model inspired by create-t3-app's installer pattern:

1. **Base templates** (4 total): One per framework (Next.js, React+Vite, Python/FastAPI, Node/Express). Each is a minimal, working app skeleton.
2. **Feature installers** (4 features x 4 frameworks = 16 modules): Each installer knows how to add one feature (chat, RAG, agents, MCP) to one framework base. An installer copies files, adds dependencies, and modifies config.
3. **Provider adapters** (2 per language): Claude API adapter and Ollama adapter for JS/TS and Python. Features reference a provider interface; the adapter swaps the implementation.
4. **Vector store configs** (per supported store): Configuration fragments for SQLite-vec, Pinecone, Weaviate, etc.

This gives 4 + 16 + 4 + N maintainable units instead of 4 x 4 x 2 x N monolithic templates.

### Component Boundaries

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| **CLI Shell** | Parse args, run interactive wizard, validate inputs, display progress | Scaffold Engine |
| **Scaffold Engine** | Orchestrate template assembly: resolve base, apply feature installers in order, apply provider adapter, merge dependencies | Template Registry, Feature Installers, Post-Processors |
| **Template Registry** | Store and retrieve base framework templates (static file trees) | Scaffold Engine (read-only) |
| **Feature Installers** | Add one feature to one framework: copy files, declare dependencies, declare env vars | Scaffold Engine (called by), Template Registry (reads shared snippets) |
| **Provider Adapters** | Swap AI provider implementation (Claude vs Ollama) without changing feature code | Feature Installers (consumed by) |
| **Vector Store Configs** | Provide connection config, schema, and client setup for each vector store option | RAG Feature Installer (consumed by) |
| **Post-Processors** | Merge package.json/requirements.txt, run prettier/black, git init, write .env.example | Scaffold Engine (called last) |

### Data Flow

```
User Input (wizard answers)
    |
    v
CLI Shell --> UserConfig {
    framework: "nextjs" | "react-vite" | "fastapi" | "express",
    features: ["chat", "rag", "agents", "mcp"],
    aiProvider: "claude" | "ollama",
    vectorStore: "sqlite-vec" | "pinecone" | "weaviate",
    projectName: string
}
    |
    v
Scaffold Engine:
    1. Copy base template for chosen framework --> /tmp/scaffold/
    2. For each selected feature (in dependency order):
       a. Run feature installer: copy feature files into scaffold
       b. Collect dependencies, env vars, config patches
    3. Apply provider adapter (swap AI client implementation)
    4. Apply vector store config (if RAG selected)
    5. Run post-processors:
       a. Merge all collected dependencies into package.json / requirements.txt
       b. Generate .env.example from collected env vars
       c. Format code (prettier for JS/TS, black for Python)
       d. git init + initial commit
    6. Move /tmp/scaffold/ --> ./projectName/
    |
    v
Output: Working project directory, ready to run
```

## Patterns to Follow

### Pattern 1: File-Copy Composition (not string templating)

**What:** Templates are real source files organized by framework and feature. No EJS/Handlebars. The scaffold engine copies files and merges them, rather than rendering template strings.

**Why:** create-t3-app proved this works. Templates are valid, lintable, testable code. Developers maintaining templates can run them directly. The alternative (EJS templates full of `<% if (feature === 'rag') %>`) becomes unmaintainable as combinations grow.

**When:** Always for new file generation. The only exception is small dynamic values (project name in package.json), which use simple string replacement.

**Example directory structure:**
```
templates/
  bases/
    nextjs/           # Minimal Next.js app skeleton
      package.json
      src/
        app/
          page.tsx
          layout.tsx
    react-vite/       # Minimal React+Vite skeleton
    fastapi/          # Minimal FastAPI skeleton
    express/          # Minimal Express skeleton

  features/
    chat/
      nextjs/         # Chat files specific to Next.js
        src/app/chat/page.tsx
        src/app/api/chat/route.ts
      react-vite/     # Chat files specific to React+Vite
        src/pages/Chat.tsx
        server/routes/chat.ts
      fastapi/
        app/routes/chat.py
        app/templates/chat.html
      express/
        routes/chat.js
        public/chat.html
    rag/
      nextjs/
      react-vite/
      fastapi/
      express/
    agents/
      ...
    mcp/
      ...

  providers/
    claude/
      ts/             # TypeScript Claude client wrapper
        ai-client.ts
      python/         # Python Claude client wrapper
        ai_client.py
    ollama/
      ts/
        ai-client.ts
      python/
        ai_client.py

  vectorstores/
    sqlite-vec/
      ts/
        vector-store.ts
      python/
        vector_store.py
    pinecone/
      ...
```

### Pattern 2: Installer Module Interface

**What:** Each feature installer is a module exporting a standard interface. The scaffold engine calls installers uniformly without knowing feature internals.

**When:** Every feature uses this pattern.

**Example:**
```typescript
// types/installer.ts
interface FeatureInstaller {
  name: string;
  requires?: string[];          // other features this depends on
  frameworks: FrameworkId[];     // which frameworks this supports

  install(ctx: ScaffoldContext): Promise<InstallResult>;
}

interface ScaffoldContext {
  framework: FrameworkId;
  projectDir: string;           // where we're building
  aiProvider: 'claude' | 'ollama';
  vectorStore?: VectorStoreId;
  features: string[];           // all selected features
}

interface InstallResult {
  dependencies: Record<string, string>;     // npm packages or pip packages
  devDependencies?: Record<string, string>;
  envVars: Record<string, string>;          // VAR_NAME: "description"
  scripts?: Record<string, string>;         // package.json scripts to add
}
```

### Pattern 3: Provider Abstraction Layer

**What:** Feature templates import from a `@/lib/ai-client` path. The provider adapter writes that file with the correct implementation (Anthropic SDK vs Ollama client). Features never import provider SDKs directly.

**Why:** This avoids duplicating every feature template per provider. A chat feature for Next.js is one template set regardless of Claude vs Ollama. Only the ai-client file changes.

**Example:**
```typescript
// What feature templates import (stable interface):
// lib/ai-client.ts
export function streamChat(messages: Message[]): ReadableStream;
export function generateEmbedding(text: string): Promise<number[]>;

// Claude provider adapter writes:
import Anthropic from '@anthropic-ai/sdk';
export function streamChat(messages) { /* Claude impl */ }

// Ollama provider adapter writes:
import { Ollama } from 'ollama';
export function streamChat(messages) { /* Ollama impl */ }
```

### Pattern 4: Dependency Collection and Merge

**What:** Each installer returns its required dependencies. The scaffold engine collects all of them and writes a single merged package.json/requirements.txt at the end, rather than each installer modifying the file.

**Why:** Avoids race conditions, conflicting writes, and makes it easy to detect version conflicts between features.

## Anti-Patterns to Avoid

### Anti-Pattern 1: Monolithic EJS/Handlebars Templates

**What:** Using template engines with heavy conditional logic inside source files.
**Why bad:** Templates become unreadable. Cannot lint or test templates. Every new feature adds conditionals to every template file. Maintenance cost grows multiplicatively.
**Instead:** File-copy composition with separate files per framework per feature.

### Anti-Pattern 2: Single Template Tree with Feature Flags

**What:** One massive template directory with `if` blocks everywhere to conditionally include features.
**Why bad:** create-t3-app explicitly avoids this. It leads to "template spaghetti" where understanding what code will be generated requires mentally evaluating all conditionals.
**Instead:** Separate base + feature overlay directories. Each overlay is a complete, understandable file set.

### Anti-Pattern 3: Runtime Code Generation (AST Manipulation)

**What:** Using jscodeshift or ts-morph to programmatically modify generated source code.
**Why bad:** Massively overengineered for initial scaffolding. AST tools are for codemods on existing codebases, not generating new projects. Adds enormous complexity for zero user benefit.
**Instead:** Pre-written source files. The only "generation" is copying and merging.

### Anti-Pattern 4: Template Engine for Cross-Language Templates

**What:** Trying to use one template to generate both TypeScript and Python versions of a feature.
**Why bad:** The languages are too different. A "universal chat template" that generates both TS and Python will be unreadable and fragile.
**Instead:** Separate template trees per language family. Accept the duplication -- it's easier to maintain two clear implementations than one convoluted meta-template.

## Key Architecture Decisions

### Decision 1: Static File Trees vs Template Engine

**Recommendation: Static file trees (file-copy composition)**

Rationale: create-t3-app, Peezy CLI, and the most successful scaffolders all use this approach. Templates are real code. The only dynamic parts (project name, port numbers) use simple `{{PROJECT_NAME}}` string replacement in a post-processing step -- no full template engine needed.

### Decision 2: How to Handle the Framework x Feature Matrix

**Recommendation: Layered composition (base + feature overlays)**

The 4 x 4 matrix (frameworks x features) requires 16 feature installer modules. This is manageable because:
- Each module is small (typically 3-8 files)
- Each module is independently testable
- Adding a new framework means adding 4 new installer modules (one per feature) plus 1 base
- Adding a new feature means adding 4 new installer modules (one per framework)

Growth is additive (N + M), not multiplicative (N * M).

### Decision 3: Frontend-Backend Split for Full-Stack Frameworks

**Recommendation: Different treatment for monolithic vs split frameworks**

- **Next.js**: Monolithic (frontend + API routes in one project). Feature installers add both UI and API files.
- **React+Vite**: Split. Base template includes a minimal Express/Fastify API server. Feature installers add frontend components AND backend routes.
- **FastAPI**: Backend-only. Feature installers add API endpoints + minimal HTML templates (Jinja2) for UI, or generate a separate static frontend.
- **Express**: Backend-only. Same approach as FastAPI.

For React+Vite, FastAPI, and Express, the scaffolded project should be a monorepo with `web/` and `api/` (or `frontend/` and `backend/`) directories when a frontend is needed.

### Decision 4: Where MCP Fits

MCP is different from the other features (chat, RAG, agents) because it is infrastructure/protocol scaffolding, not a user-facing feature. The MCP installer should:
- Generate an MCP server skeleton with example tools
- Generate an MCP client wrapper that features can use
- For agent features, wire MCP tools into the agent's tool registry

MCP should be installable independently (just the server/client scaffold) or as a dependency of the agents feature.

## Suggested Build Order

Based on component dependencies, build in this order:

```
Phase 1: CLI Shell + Scaffold Engine + Post-Processors
         (the plumbing -- can test with a trivial "hello world" base template)
         Dependencies: none

Phase 2: Base Templates (4 framework skeletons)
         (produces minimal working apps from CLI)
         Dependencies: Phase 1

Phase 3: Provider Adapters + Chat Feature Installers
         (first real AI feature, proves the composition model works)
         Dependencies: Phase 2

Phase 4: RAG Feature Installers + Vector Store Configs
         (adds document pipeline, depends on provider adapters)
         Dependencies: Phase 3

Phase 5: Agent Feature Installers + MCP Feature Installers
         (most complex features, may depend on chat for UI, RAG for knowledge)
         Dependencies: Phase 3, optionally Phase 4
```

**Why this order:**
- Phase 1 is pure infrastructure with no template content -- fastest to build, enables testing everything else
- Phase 2 validates the file-copy model works end-to-end before investing in features
- Chat is the simplest AI feature (request/response streaming) -- proves the provider abstraction works
- RAG builds on the provider layer (needs embeddings) and adds vector store complexity
- Agents and MCP are the most complex and least standardized -- benefit from having the architecture proven first

## Scalability Considerations

| Concern | At 4 frameworks | At 8 frameworks | At 15+ frameworks |
|---------|-----------------|-----------------|-------------------|
| Template maintenance | 16 feature modules, manageable | 32 modules, needs automation/testing | Consider plugin system for community contributions |
| Testing | Manual smoke tests + CI | Automated scaffold + run tests per combo | Matrix CI with selective testing |
| Provider adapters | 2 adapters x 2 languages = 4 files | Same (providers are language-scoped) | Same |
| CLI wizard complexity | Simple list selection | Grouped/categorized selection | Searchable/filtered selection |

At scale (8+ frameworks), consider:
- **Template testing harness**: CI that scaffolds every valid combination and runs `npm start`/`python main.py` to verify it boots
- **Plugin architecture**: Allow community-contributed framework bases and feature installers via a plugin manifest
- **Template versioning**: Each template declares its minimum CLI version, enabling independent template updates

## Sources

- [create-t3-app GitHub](https://github.com/t3-oss/create-t3-app) - File-copy composition pattern, installer modules, modular template architecture (HIGH confidence)
- [create-t3-app docs - Folder Structure](https://create.t3.gg/en/folder-structure) - Generated project structure patterns (HIGH confidence)
- [Peezy CLI](https://github.com/Sehnya/peezy-cli) - Embedded templates, offline-first, deterministic scaffolding (MEDIUM confidence)
- [TiLoKit](https://github.com/tienld-0801/tilokit) - Multi-framework CLI in Go, per-framework template approach (MEDIUM confidence)
- [@ainative/ai-kit-cli](https://registry.npmjs.org/%40ainative%2Fai-kit-cli) - AI-focused scaffolder with feature generation (MEDIUM confidence)
- [create-fullstack](https://github.com/jchen42703/create-fullstack) - Plugin/augmentor approach to combinatorial explosion (LOW confidence - small project)
- [full-stack-ai-agent-template](https://github.com/vstorm-co/full-stack-ai-agent-template) - Fixed stack + toggleable features approach (MEDIUM confidence)
- [Yeoman composability docs](https://yeoman.io/authoring/composability.html) - Generator composition patterns (HIGH confidence)
- [npm-compare: plop vs hygen vs yeoman](https://npm-compare.com/hygen,plop,yeoman-generator) - Scaffolding tool comparison (MEDIUM confidence)
- [MCP TypeScript templates](https://github.com/pshaddel/mcp-template) - MCP server scaffolding patterns (MEDIUM confidence)
- [freeCodeCamp MCP handbook](https://www.freecodecamp.org/news/how-to-build-a-custom-mcp-server-with-typescript-a-handbook-for-developers/) - MCP architecture reference (MEDIUM confidence)
