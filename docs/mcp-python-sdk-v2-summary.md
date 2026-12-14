# MCP Python SDK (v2) — Website Summary (10-page style)

> Source: https://py.sdk.modelcontextprotocol.io/ (English pages, v2 stable line)  
> Scope: Home, What’s new in v2, Get started, Servers, Inside your handler, Running your server, Clients, Advanced, Protocol versions (and key linked concepts across them).  
> Note: This is an original summary for study/CV notes, not a copy of the site.

---

## Page 1 — What MCP is + What the Python SDK gives you

### MCP in one sentence
The **Model Context Protocol (MCP)** is a standard way for applications to provide context and capabilities to LLMs, separating *how context/capabilities are provided* from the model interaction itself.

### What the Python SDK is for
The official Python SDK lets you build both sides:
- **MCP servers**: expose tools, resources, and prompts to any MCP host.
- **MCP clients**: connect to any MCP server.

It supports the standard transports:
- **stdio** (local subprocess)
- **Streamable HTTP** (network/deployable)
- **SSE** (legacy/older transport; still supported for compatibility)

### Core quick-start idea (the “why this is nice”)
A server can be as small as a Python file with typed functions:
- Type hints become input schema
- Return values become structured output/content
- Decorators register capabilities
- SDK handles protocol/validation/serialization

Example concept from docs:
- `@mcp.tool()` for model-callable actions
- `@mcp.resource("...")` for readable context/data (including URI templates)

### Minimal mental model
- You write normal Python functions.
- SDK turns them into MCP capabilities.
- A host/client discovers and calls them over a transport.

---

## Page 2 — v2 at a glance (what changed and why it matters)

The v2 docs frame the release as **two big changes at once**:
1. **SDK rebuilt** (API shape/engine/ergonomics)
2. **Protocol moved** to **2026-07-28** (while still serving older clients)

### Big SDK changes
- **`FastMCP` renamed to `MCPServer`** (`from mcp.server import MCPServer`)
  - Decorator style (`@mcp.tool()`, `@mcp.resource()`, `@mcp.prompt()`) remains familiar.
- **New first-class `Client`**
  - One object, one lifecycle: `async with Client(...) as client:`
  - Connects and negotiates automatically.
  - Accepts URL, stdio params, transport, or even a server object (in-memory tests).
- **Low-level `Server` rebuilt (not just renamed)**
  - Handler shape is more explicit: `async (ctx, params) -> result`
  - You return full result objects (no implicit wrapping in many cases).
  - More strict/explicit behavior (less magic).
- **Types moved/standardized**
  - Wire types aligned with `mcp-types` package (SDK re-exports via `mcp.types`).
  - Python attrs are **snake_case** (wire JSON remains camelCase).
  - Validation is stricter (unknown fields handling, protocol-schema validation).

### Big protocol/runtime behavior changes (important in practice)
- **Sync handlers run on worker threads** (don’t block event loop).
- **Exceptions inside tools**: tool errors vs protocol errors are distinguished more strictly.
- **Input/output validation is stricter** in places that used to be lenient.
- **URI templates follow real RFC 6570 matching rules** (stricter, safer).
- **Streamable HTTP lifespan runs once** (shared state across sessions/requests) instead of per session/request in old patterns.
- **HTTP stack moved to `httpx2`** (TLS/cert behavior may differ in minimal environments).

### Protocol changes (2026-07-28) you should remember
- No classic initialize handshake in the same way for modern path; discovery/metadata flow changes.
- No server-initiated client requests in the same old push style on 2026 path (multi-round-trip pattern replaces some cases).
- Subscriptions/notifications model evolves (single stream model in 2026 direction).
- SDK can serve both old and new protocol clients (compatibility focus).

---

## Page 3 — Get Started (install, first server, real host, testing)

### Install
- Python **3.11+**
- Install with `mcp[cli]` to get the `mcp` CLI:
  - `uv add "mcp[cli]"` or `pip install "mcp[cli]"`

### Recommended workflow from docs
1. **Create a server file** (`server.py`) with `MCPServer(...)`
2. **Run with Inspector**: `uv run mcp dev server.py`
3. **Test tools/resources interactively**
4. **Connect to a real host** (Claude Desktop / Claude Code / other MCP hosts)
5. **Write automated tests** using in-memory client

### First server pattern (core)
- Create server: `mcp = MCPServer("Demo")`
- Register tool: `@mcp.tool()`
- Register resource: `@mcp.resource("greeting://{name}")`
- Run via CLI/dev tools

### Why the docs push local running
The docs strongly encourage copying/running examples because:
- you see generated schemas from type hints
- you get editor autocomplete/type checking benefits
- you understand how little protocol boilerplate is needed

### Testing philosophy (important)
Examples are meant to be runnable and testable with an **in-memory client**:
```python
from mcp import Client
async with Client(mcp) as client:
    result = await client.call_tool("add", {"a": 1, "b": 2})
```
No subprocess, no ports, no network. This is the fastest feedback loop for server development.

---

## Page 4 — Servers: the 3 primitives (Tools, Resources, Prompts)

This section is the heart of MCP server design.

## 1) Tools (model-controlled actions)
**What:** Functions the model chooses to call to do work.
**Use when:** the model needs to take an action, compute something, fetch dynamic data, or mutate state.

Examples:
- `add(a,b)` calculator
- `search_jobs(...)`
- `send_email(...)`
- `import_resume_file(path)`

### Key properties
- Declared with `@mcp.tool()`
- Input schema comes from Python type hints
- Docstring/metadata help the model understand usage
- Return can be text/content and/or structured output (depending on pattern)

### Structured Output (important subtopic)
The docs split “tools” and “structured output”:
- Tools = callable capability
- Structured output = shape/contract of returned data
This matters when clients/apps want machine-readable results (`structured_content`) instead of parsing text.

## 2) Resources (application-controlled context)
**What:** Readable data/context exposed by URI.
**Use when:** you want to provide context the app/user can load (not necessarily a model-chosen action).

Examples:
- `resume://current`
- `jobs://all`
- `jobs://{job_id}`
- file/config snapshots

### Key properties
- Declared with `@mcp.resource("...")`
- Can be static or templated URIs
- App/client decides when to read them
- Good for inspectable context and reproducible state

### URI Templates (subtopic)
v2 uses real RFC 6570 URI template behavior (stricter, safer):
- more correct matching
- path traversal protections
- bad templates fail earlier (decoration time)

## 3) Prompts (user-controlled templates)
**What:** Reusable prompt/message templates invoked by the user (slash-command/menu style).
**Use when:** you want a standard workflow/template for the user.

Examples:
- `tailor_resume(job_id)`
- `write_outreach(job_id, tone)`
- `interview_prep(job_id)`

### Key properties
- Declared with `@mcp.prompt()`
- Returns messages/prompt content the host can pass to the model
- User chooses when to invoke (not the model, not the app silently)

### Quick comparison (must know)
- **Tool** = “Do something now” (model-controlled)
- **Resource** = “Read this context/data” (app-controlled)
- **Prompt** = “Run this reusable workflow/template” (user-controlled)

---

## Page 5 — More server features (completions, media, errors)

## Completions
Servers can provide autocomplete suggestions for:
- prompt arguments
- resource template arguments

Why it matters:
- better UX in clients/hosts
- fewer invalid arguments
- helpful for IDs, enums, categories, dynamic values

## Images, audio, icons (media)
Tools/results can include more than plain text:
- images
- audio
- resource links / embedded resources
- icons/metadata for display

This is useful for richer MCP apps (not just text bots), e.g. charts, screenshots, generated audio, branded tool UIs.

## Handling errors (critical distinction)
The docs emphasize a practical split:

### 1) Errors the model can recover from (tool-level failures)
- Returned as tool error results (e.g. `is_error=True` / `ToolError` style semantics)
- Message is useful to the model so it can retry or adjust

### 2) Protocol/internal errors the model must not see
- Raised as protocol/server errors (sanitized in some paths)
- Internal details should stay in logs, not leak to model/client UI

### Why this matters
If you throw the wrong kind of error:
- you may hide useful recovery info from the model, or
- you may leak internal details / break expected client behavior

Rule of thumb:
- “User/model can fix this input or retry” -> tool error
- “Server bug / invalid protocol state / internal failure” -> real exception/protocol error

---

## Page 6 — Inside your handler (Context, deps, lifespan, elicitation)

This section covers what your tool/resource/prompt code can access *besides* its arguments.

## Context (`ctx`)
A handler can ask for context to access request/runtime features such as:
- request/session metadata
- progress reporting
- logging/notifications helpers
- server/app state access (depending on API path)

Use `Context` when the function needs runtime capabilities, not just inputs.

## Dependencies (`Resolve`)
Dependencies let you inject values the model never sees.
- Annotate a parameter with `Resolve(fn)`
- SDK calls your resolver to fill it in
- Resolver can also trigger user input/elicitation flows

Why this is powerful:
- separates “model-provided args” from “app-provided/runtime-provided args”
- cleaner tool signatures
- reusable server-side logic

## Lifespan
Lifespan manages startup/shutdown resources (DB pools, HTTP clients, caches).
- initialize once at startup
- clean up on shutdown
- share state safely through context/lifespan state

v2 note: streamable HTTP lifespan behavior changed (runs once/shared more broadly than old per-session/request patterns), which is good for performance but means per-request resources should be created in handlers.

## Elicitation (ask the user for more info)
If a tool needs missing info mid-call (e.g., “how many copies?”), the server can request user input.

In v2 docs, preferred direction is often:
- `Resolve(...)` + `Elicit(...)` patterns for portability across protocol eras

## Multi-round-trip requests (2026-07-28 era)
For modern protocol behavior, some “ask client/user” flows are modeled as:
- tool returns an “input required” style result
- client answers
- call continues/retries with provided answers

This preserves compatibility across old/new client behaviors when designed well.

## Sampling and roots
Available in the ecosystem, but docs note deprecations/changes in protocol direction.
- Sampling: ask client/model side for completion/help
- Roots: workspace/root context concepts
Useful to know, but design new systems carefully around current guidance.

## Progress, cancellation, logging, subscriptions
- **Progress**: report long-running work status
- **Cancellation**: handle client cancellations cleanly (avoid unsafe retries blindly)
- **Logging**: send operational logs to stderr/logging system (never corrupt stdio transport)
- **Subscriptions**: notify clients about resource/tool changes

---

## Page 7 — Running your server (transports, CLI, deployment basics)

## Transport choice (the main runtime decision)
### `stdio` (default)
- Host launches your server as a subprocess
- Messages go over stdin/stdout
- Best for local MCP integrations

**Critical rule:** stdout is protocol wire in stdio mode.
- Don’t print debug noise to stdout
- Use logging/stderr-safe patterns

### `streamable-http`
- Real HTTP server (deployable)
- Default path commonly `/mcp` (configurable)
- Good for remote/shared deployments

### `sse` (legacy)
- Older HTTP transport
- Keep for backward compatibility only
- Don’t choose for new builds

## `mcp.run()`
- Blocking call that starts serving
- Defaults to `stdio`
- Transport-specific options go to `run(...)`, not to `MCPServer(...)`

Examples of run-time concerns:
- host/port
- path
- JSON response mode
- stateless mode
- security/limits/timeouts

## Important v2 API boundary
- `MCPServer(...)` = what the server *is* (name, instructions, lifespan, etc.)
- `run(...)` / app builders = how it is *served* (transport, host, port, HTTP options)

## `mcp` CLI (from `[cli]` extra)
- `mcp dev server.py` → run with Inspector (dev loop)
- `mcp run server.py` → run server directly
- `mcp install server.py` → install into Claude Desktop
- `mcp version` → show SDK version

Notes:
- `mcp dev` needs Node/npm tooling for Inspector (`npx` available)
- CLI can build ephemeral envs; v2 docs mention pinning behavior improvements

## Deploy/scale highlights (from running/deploy sections)
- Streamable HTTP is the production path
- Understand stateless vs stateful behavior
- Legacy clients may need session stickiness
- 2026-era stateless requests reduce coupling to one worker (but some multi-round-trip state still needs care)
- Configure security (DNS rebinding protection / allowed hosts) when exposing beyond localhost

---

## Page 8 — Clients (how to consume MCP servers in Python)

## `Client` is the high-level API
One object, async context manager:
```python
from mcp import Client
async with Client("http://localhost:8000/mcp") as client:
    ...
```

### What `Client(...)` can connect to
- URL string (Streamable HTTP)
- `StdioServerParameters` (launch subprocess)
- custom transport context manager
- in-memory server object (`Client(mcp)`) for tests

## What you get after connect
Common properties:
- `client.server_info`
- `client.server_capabilities`
- `client.protocol_version`
- `client.instructions`

## Core client operations
- `list_tools()` / `call_tool(name, args)`
- `list_resources()` / `list_resource_templates()` / `read_resource(uri)`
- `list_prompts()` / `get_prompt(name, args)`
- `complete(...)` for completions

## Tool results shape (important)
`call_tool()` returns a result object with:
- `content`: model-facing content blocks (text/image/audio/resource/etc.)
- `structured_content`: machine-readable JSON data (when provided)
- `is_error`: tool-level failure indicator

### Practical rule
- Use `structured_content` for app logic when available
- Use `content` for display/model context
- Always check `is_error`

## Error behavior on client side
- Tool failures usually come back as result with `is_error=True` (not Python exception)
- Protocol/transport/session failures raise exceptions (e.g. timeout/connection/session errors)

## Timeouts, pagination, lost requests
- `read_timeout_seconds` can be set on client or per call
- `list_*` APIs may paginate (`cursor`, `next_cursor`)
- Handle timeout/connection closed/session-not-found cases explicitly
- Don’t blindly retry non-idempotent tool calls after timeout

## Advanced client topics (from client section)
- callbacks (sampling/elicitation handlers)
- transports customization (custom httpx2 client, headers, auth)
- OAuth / identity assertion
- multiple servers (session groups)
- subscriptions
- caching

---

## Page 9 — Advanced topics + protocol versions (power features)

## Advanced section (when `MCPServer` is not enough)
The docs position “Advanced” as escape hatches, not the default path.

### Low-level `Server`
Use when you need:
- full control over handler registration
- custom JSON-RPC methods
- manual schema/result control
- behavior `MCPServer` abstracts away

Tradeoff: more power, more responsibility (less automatic validation/help).

### Pagination
For large list results (`tools`, `resources`, etc.) when one page is not enough.

### Middleware
Intercept/wrap inbound handling for cross-cutting concerns (auth checks, logging, policy, routing decisions).

### Header parameters
Expose selected tool args through headers for gateway/routing/rate-limiting use cases (advanced infra integration).

### Extensions / MCP Apps / Skills
- Extensions: protocol capability bundles (namespaced)
- MCP Apps: richer app/UI-oriented extension patterns
- Skills: reusable capability packaging patterns (ecosystem/tooling direction)

## Protocol versions (client negotiation)
MCP now spans handshake-era and 2026-era behaviors.

### `mode="auto"` (default)
- Try modern discovery path
- Fallback to legacy initialize handshake when needed
- Best default for compatibility

### `mode="legacy"`
- Force old handshake-era behavior
- Useful when you rely on legacy push-style features/callback patterns

### Pinned modern mode (e.g. `2026-07-28`)
- Skip negotiation round trip
- Assumes server supports that version
- Can pair with saved `prior_discover` info for reconnect efficiency

### Practical takeaway
- Default to **auto**
- Use **legacy** only for specific compatibility reasons
- Pin versions only when you control both ends and want predictable behavior

---

## Page 10 — Practical cheat sheet (for building your own JobFit MCP server)

## Design map for a real project (JobFit example)

### Tools (model actions)
- `save_resume(text)`
- `import_resume_file(path)`  ✅ (PDF/DOCX/TXT/MD parsing)
- `add_job(...)`
- `list_jobs()`, `get_job(job_id)`
- `analyze_fit(job_id)`
- later: `search_jobs(...)`, `draft_outreach(...)`

### Resources (readable context)
- `resume://current`
- `jobs://all`
- `jobs://{job_id}`
- maybe `jobs://{job_id}/analysis`

### Prompts (user workflows)
- `tailor_resume(job_id)`
- `write_outreach(job_id, tone)`
- `interview_prep(job_id)`

## Good implementation habits (from docs)
- Keep stdio clean (no `print()` to stdout)
- Use type hints and clear docstrings
- Return clear errors for bad inputs/files
- Use tool errors for recoverable issues
- Use lifespan for shared expensive resources (DB/HTTP clients)
- Test with `Client(mcp)` in-memory first, then Inspector, then host integration

## Local dev loop (no AI agent needed)
1. Run Inspector: `uv run mcp dev server.py`
2. Manually test tools/resources/prompts in UI
3. Fix schema/validation/errors
4. Add pytest with in-memory `Client`
5. Only then connect to OpenCode/Claude Desktop

## v2-specific things to remember
- Use `MCPServer` (not `FastMCP`)
- Transport options go in `run()` / app builder, not constructor
- snake_case attrs in Python types
- Stricter validation than v1
- 2026 protocol compatibility exists, but some old push patterns changed (know `legacy` vs `auto`)

## Final takeaway
The MCP Python SDK v2 is designed to make MCP servers feel like “typed Python functions with superpowers”:
- **Tools** for actions
- **Resources** for context
- **Prompts** for reusable workflows
…and a modern client/runtime stack that works locally (stdio) and in production (Streamable HTTP) with strong testing support.