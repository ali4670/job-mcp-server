# JobFit MCP Server

A real, working **Model Context Protocol (MCP)** server that turns an AI client into a job-search assistant: store your resume, save job postings, score how well you fit, and generate ready-to-use tailoring, outreach, and interview-prep workflows.

Built with **Python**, **`uv`**, and the **MCP Python SDK v2** (`mcp[cli]`).

This is not a toy demo: it exercises all **three MCP primitives** in one coherent use case.

| Primitive | Direction | What it covers here |
|---|---|---|
| **Tools** | model-controlled actions | save/import resume, add/list/get jobs, analyze fit |
| **Resources** | app-controlled readable data | `resume://current`, `jobs://all`, `jobs://{job_id}` |
| **Prompts** | user-controlled templates | resume tailoring, recruiter outreach, interview prep |

---

## Why this project matters

It demonstrates practical AI tooling engineering:

- Designing an MCP server from scratch (tools, resources, prompts)
- Picking the right primitive for each job instead of exposing everything as a tool
- Local persistence with JSON (no database, no external API keys)
- Handling real files: `.txt`, `.md`, `.pdf` (`pypdf`), `.docx` (`python-docx`)
- Text normalization + keyword matching to estimate resume/job fit
- Safe local-only design over **stdio** (no network calls, no credentials)

---

## Features

### Tools (model-controlled actions)

| Tool | Arguments | What it does |
|---|---|---|
| `ping` | — | Health check, returns `pong` |
| `save_resume` | `text` | Save resume text |
| `get_resume` | — | Return the saved resume text |
| `import_resume_file` | `path` | Import a `.txt` / `.md` / `.pdf` / `.docx` file and save the extracted text |
| `add_job` | `company`, `title`, `description`, `url=""` | Save a job posting and return its generated id |
| `list_jobs` | — | List all saved jobs (id, title, company, status) |
| `get_job` | `job_id` | Return one job's full details |
| `analyze_fit` | `job_id` | Compare resume vs job, return score + matched/missing skills |

### Resources (app-controlled data)

| URI | Returns |
|---|---|
| `resume://current` | The current saved resume text |
| `jobs://all` | All saved jobs as JSON |
| `jobs://{job_id}` | One job as JSON (templated resource) |

### Prompts (user-controlled workflows)

| Prompt | Arguments | Produces |
|---|---|---|
| `tailor_resume` | `job_id` | Prompt to rewrite summary/bullets for a specific job, honestly |
| `write_outreach` | `job_id`, `tone="professional"` | Short recruiter/hiring-manager message with subject line |
| `interview_prep` | `job_id` | 10 likely questions, answer points, gaps, 30-second pitch |

---

## How it works

1. An MCP client (OpenCode, Claude Desktop, MCP Inspector, ...) launches `server_full.py` as a local process.
2. They speak MCP over **stdio**.
3. The client discovers the tools, resources, and prompts.
4. A tool call loads `data.json`, updates it, and writes it back.
5. Resources expose that same data read-only by URI.
6. Prompts combine your stored resume + a stored job into a complete, reusable AI instruction.

```text
User / AI client
   |
   |  MCP over stdio (JSON-RPC)
   v
JobFit MCP Server (server_full.py)
   |
   |  read / write
   v
data.json  (local storage: resume, jobs, tailored_resumes, drafts)
```

There are **no external services and no API keys**. Everything stays on your machine.

---

## Project structure

```text
job-mcp-server/
├── server_full.py          # Full reference server: tools + resources + prompts
├── server.py               # Tools-only version (earlier build)
├── server_my_copy.py       # Practice copy (rebuilt by hand, in progress)
├── main.py                 # Scratch uv scaffold demo (not part of the server)
├── data.example.json       # Example storage shape (safe to commit)
├── data.json               # Your real data (gitignored, created on first run)
├── docs/
│   ├── mcp-python-sdk-v2-summary.md    # MCP Python SDK v2 notes
│   └── mcp-python-sdk-v2-summary.pdf   # Same notes as a 9-page PDF
├── pyproject.toml          # Project metadata + dependencies
├── uv.lock                 # Locked dependency versions
└── src/job_mcp_server/     # uv package scaffold (not the runtime entry point)
```

---

## Requirements

- Python **3.13+**
- [`uv`](https://docs.astral.sh/uv/)
- An MCP-compatible client (optional for manual testing: MCP Inspector)

---

## Setup (A to Z)

### 1) Clone and install

```bash
git clone https://github.com/ali4670/job-mcp-server.git
cd job-mcp-server
uv sync
```

### 2) Optional: PDF / Word import

`import_resume_file` lazy-imports these only when needed:

```bash
uv add pypdf python-docx
```

Without them, `.txt` and `.md` still work; PDF/DOCX calls return a clear install hint instead of crashing.

### 3) Run the server manually (MCP Inspector)

```bash
uv run mcp dev server_full.py
```

Inspector opens in your browser. You can call tools, read resources, and list prompts without writing a client.

### 4) Or connect a real MCP client

Add to your OpenCode config (`~/.config/opencode/opencode.jsonc`):

```jsonc
{
  "mcp": {
    "servers": {
      "jobfit": {
        "type": "local",
        "command": ["uv", "run", "--directory", "E:\\AI\\job-mcp-server", "python", "server_full.py"]
      }
    }
  }
}
```

Restart the client, then ask it to call `ping`. You should get `pong`.

### 5) Smoke test

```bash
uv run python server.py
```

It will look like it "hangs" — that is correct. A stdio MCP server waits for a client on stdin.

> stdio rule: never `print()` to stdout in a server file. stdout carries the MCP protocol; stray prints corrupt the stream. Return strings from tools instead.

---

## Demo flow

```text
1. import_resume_file("C:/Users/me/Documents/resume.pdf")
   → Resume imported from resume.pdf (3120 chars). Preview: Ali Ahmed ...

2. add_job(
     company="Acme",
     title="Backend Engineer",
     description="Python, Docker, PostgreSQL, REST APIs ...",
     url="https://acme.com/jobs/1"
   )
   → Job saved with id: 6f1c..., title: Backend Engineer at Acme.

3. analyze_fit("6f1c...")
   → Fit score: 64%
     Job: Backend Engineer @ Acme
     Matched (9): api, docker, postgresql, python, ...
     Missing (5): ci cd, kubernetes, redis, ...
```

Then:

- **Resource** `jobs://all` → your full job list as JSON
- **Prompt** `tailor_resume("6f1c...")` → a ready prompt containing the job description, your resume, and truthfulness rules
- **Prompt** `interview_prep("6f1c...")` → includes the computed fit analysis, so the model can target real gaps

---

## Data model

`data.json` (created next to the server file on first write):

```json
{
  "resume": "",
  "jobs": [
    {
      "id": "6f1c2a7e-...",
      "company": "Acme",
      "title": "Backend Engineer",
      "description": "Python, Docker, PostgreSQL ...",
      "url": "https://acme.com/jobs/1",
      "status": "saved"
    }
  ],
  "tailored_resumes": [],
  "drafts": []
}
```

The path is anchored to the server file, so it is the same file no matter which directory you launch from:

```python
DATA_FILE = Path(__file__).parent / "data.json"
```

`tailored_resumes` and `drafts` are reserved for the next iteration.

---

## Design notes

- **`server_full.py` is the reference implementation.** It is the file to read and run.
- **`server.py` is the tools-only build** from the first pass. Same behaviour, less structure.
- **`server_my_copy.py` is a learning copy** being rebuilt by hand, step by step. It is intentionally incomplete.
- **Why prompts instead of one mega-tool?** Prompts are user-invoked templates. The user decides *when* to tailor a resume or write outreach. That is a better fit than letting the model invent the workflow.
- **Why resources instead of tools for reading?** Reading `jobs://all` is not an action; it is context. Resources keep the tool list small and the intent clear.
- **No LinkedIn automation.** This server never edits profiles or posts for you. It drafts text; you review and publish manually. Unofficial automation there violates platform terms and risks your account.

---

## Security & privacy

- Your resume is **personal data**. `data.json` is **gitignored** — only `data.example.json` is committed.
- The server makes **no network requests** and needs **no credentials**.
- Tools return plain text; nothing is logged to stdout.
- File import is limited to local paths you explicitly pass.

---

## Known limitations / next steps

- Fit scoring is **keyword-based** (normalized tokens + phrase matching), not embeddings or an LLM judgement.
- Single local user; no multi-profile support.
- Scanned/image-only PDFs need OCR first — the server returns a warning instead of inventing text.
- Job status is stored but there is no dedicated `update_job_status` tool yet.
- `tailored_resumes` and `drafts` are not written by any tool yet.
- No tests yet; next step is `pytest` against the helper functions.

---

## Documentation

- [`docs/mcp-python-sdk-v2-summary.md`](./docs/mcp-python-sdk-v2-summary.md) — MCP Python SDK v2 summary
- [`docs/mcp-python-sdk-v2-summary.pdf`](./docs/mcp-python-sdk-v2-summary.pdf) — same, as a 9-page PDF

### References

- [MCP specification](https://modelcontextprotocol.io/)
- [MCP Python SDK docs](https://py.sdk.modelcontextprotocol.io/)
- [uv documentation](https://docs.astral.sh/uv/)
