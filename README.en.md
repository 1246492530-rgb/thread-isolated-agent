# all_agent

> An all-purpose agent built on [LangGraph](https://www.langchain.com/langgraph) and [deepagents](https://github.com/langchain-ai/deepagents). It reads and writes office documents, understands images, generates images, searches the web, handles Excel work, and ships administrative-office skills — served as a LangGraph Server.

## Introduction

`all_agent` is a *general-purpose agent*: a main agent (deepagent) that talks to users in Chinese and orchestrates built-in tools, MCP servers, and Sub-Agents on demand, backed by **Skills** and **Middleware** for office and data-analysis tasks.

The project treats a LangGraph `thread_id` as one **session unit** and gives every session an **isolated file workspace** (virtual filesystem `/te/{thread_id}`). At the end of a session, generated/modified files are zipped, uploaded to **MinIO**, and returned to the user as a download link.

### Core capabilities

- 📄 **Office document read & write**
  - `get_file_content` — read ppt / doc / xls / pdf / images etc. via MarkItDown;
  - `convert_file` — format conversion via Pandoc + XeLaTeX (md / docx / pptx / pdf / html …) with CJK support; the recommended flow is *write Markdown first, then convert*.
- 🖼️ **Multimodal**
  - `read_image` — describe / understand images with a vision model (VLM);
  - `generate_image` — text-to-image and image-to-image with a reference image (default SiliconFlow Kolors).
- 🌐 **Web search** — via Tavily's official MCP endpoint (`streamable_http`).
- 📊 **Excel work** — spreadsheet/data tasks are **delegated to the `excel-agent` Sub-Agent**, which drives `excel-mcp-server` (uvx / stdio). Enable with the `USE_EXCEL` switch.
- 🛠️ **Skills** — built-in administrative-office skills loaded on demand into the session workspace:
  - `data-analysis` — turn structured business data (Excel/CSV) into conclusions or reports;
  - `file-archive` — classify, tidy, and archive office files;
  - `meeting-minutes` — organize meeting materials into formal minutes;
  - `official-document` — draft notices, announcements, and formal documents.
- 🔧 **Shell command execution** — the agent can run terminal commands inside its **session-isolated directory** (paths rewritten automatically).
- 🚀 **Result delivery** — changed workspace files are auto-zipped and uploaded to MinIO with a download link.

## Software architecture

```
User / LangGraph Client（may carry base64 upload files）
        │
        ▼
   AllAgent（create_deep_agent，deepagents）
   ├─ Model   : ChatOpenAI（OpenAI-compatible, from BASE_LLM）
   ├─ Backend : ThreadIsolatedBackend
   │            per-thread_id isolated virtual FS（/te/{thread_id}）
   ├─ Middleware（in order）
   │   ├─ FileMiddle        handle uploads, copy skills into workspace,
   │   │                    inject dir tree on change, virtual/real path mapping
   │   ├─ MinioMiddle       on file changes after a turn, zip & upload to MinIO, return link
   │   ├─ anti_rate_limit   auto-retry on rate limit（3 × 90s）
   │   ├─ ExecuteMiddle     run_command tool（cwd = session workspace）
   │   └─ SkillsMiddleware  load skills from the workspace skills dir
   ├─ Tools  : get_current_time / run_command / get_file_content
   │          / convert_file / read_image / generate_image
   │          / Tavily MCP search tools
   └─ Subagents : excel-agent（mounted when USE_EXCEL=true）
                    └─ excel-mcp-server（uvx, stdio）
```

### Directory layout

```
├── main.py                  # Entry: exposes the agent graph (langgraph.json / LangServe)
├── langgraph.json           # LangGraph Server config（graphs.agent = main.py:agent）
├── Dockerfile               # Package as a LangGraph API service image
├── requirements.txt         # Python dependencies
├── .env / .env.example      # Config（.env is git-ignored — never commit secrets）
├── base/
│   └── config.py            # Global config（reads environment variables）
├── conn/                    # External-service connection layer
│   ├── llm.py               # get_llm（text）/ get_vlm（vision）
│   ├── gen_img.py           # Image-generation REST API
│   └── minio_conn.py        # MinIO client wrapper（bucket/upload/download/url）
├── content/
│   ├── all_agent.py         # Assembles the main agent（prompt, tools, middleware, subagents）
│   ├── skills/              # Skills source dir（copied into the session workspace）
│   ├── subagents/
│   │   └── excel_agent.py   # Excel Sub-Agent definition
│   ├── mcps/                # MCP clients（Tavily search, excel-mcp-server）
│   ├── mybackend/
│   │   └── runtime_util.py  # Session runtime: thread dir, ThreadIsolatedBackend
│   ├── middleware/          # Agent middleware（files/uploads, MinIO, rate limit, exec）
│   └── mytools/             # Custom tools（read doc/write doc/VLM/image gen/general）
└── utils/                   # Helper library
    ├── doc_utils/           # markitdown, base64, dir/file, zip utils
    ├── general_utils/       # download, logging, platform detection
    └── langchain_utils/     # streaming, graph snapshot, etc.
```

## Requirements

Before running, prepare the following **external services / dependencies** (all configurable via env vars):

| Dependency | Purpose | Notes |
| --- | --- | --- |
| OpenAI-compatible LLM endpoint | chat / reasoning | `MODEL_API_BASE_URL` + `OPENAI_API_KEY` + `BASE_LLM` (example: Xiaomi MiMo compatible endpoint) |
| Vision model (VLM) | image understanding | `BASE_VLM`, same compatible endpoint |
| Image-generation API | text/image-to-image | example: SiliconFlow Kolors (`IMAGE_MODEL`), reuses `OPENAI_API_KEY` |
| Tavily | web search | `TAVILY_SEARCH_KEY` |
| MinIO | artifact storage & delivery | `MINIO_*` (default `localhost:9000`, bucket `agent-bucket`) |
| `uv` / `uvx` | runs excel-mcp-server | only needed when Excel is enabled |
| Pandoc + XeLaTeX + CJK fonts | document conversion / PDF | install locally; already in the Docker image (TeX Live CJK) |

> Python 3.11+ (the Docker image is based on `langchain/langgraph-api:3.11`).

## Installation & usage

### 1. Configure environment

Copy `.env.example` to `.env` and fill in real keys (`OPENAI_API_KEY`, `TAVILY_SEARCH_KEY`, `MINIO_*`, …):

```bash
cp .env.example .env
```

Key variables:

| Variable | Meaning | Example |
| --- | --- | --- |
| `OPENAI_API_KEY` | LLM / image-gen auth key | `sk-...` |
| `MODEL_API_BASE_URL` | OpenAI-compatible base URL | `https://api.xiaomimimo.com/v1` |
| `BASE_LLM` | text model name | `mimo-v2.5-pro` |
| `BASE_VLM` | vision model name | `mimo-v2.5` |
| `IMAGE_MODEL` | image model name | `Kwai-Kolors/Kolors` |
| `TAVILY_SEARCH_KEY` | Tavily search key | `tvly-...` |
| `HOST_IP` / `MINIO_PORT` | MinIO address | `localhost` / `9000` |
| `MINIO_ACCESS_KEY` / `MINIO_SECRET_KEY` | MinIO credentials | `minio` / `minio123` |
| `USE_EXCEL` | enable the Excel Sub-Agent | `true` / `false` |
| `LANGSMITH_API_KEY` | (optional) LangSmith tracing | `lsv2_...` |

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

To enable the Excel Sub-Agent, also install `uv` (provides `uvx`) so `excel-mcp-server` can be pulled.

### 3. Run locally

- **Interactive CLI (debugging)**

  ```bash
  python -m content.all_agent
  ```

  Type `exit` to quit.

- **Run as a LangGraph Server (HTTP endpoints)**

  ```bash
  langgraph dev   # reads langgraph.json; exposes /ok, /docs, …
  ```

  For production, build an image from `Dockerfile` and deploy to LangGraph Platform.

> Uploaded files are passed as base64 in the request state field `upload_files` (each item: `data` + `metadata.filename`). `FileMiddle` decodes and writes them into the session workspace at start.

## Key mechanisms

- **Per-session file isolation**: `ThreadIsolatedBackend` lazily instantiates a separate `FilesystemBackend` per `thread_id` (root `/te/{thread_id}`, virtual-path mode) so concurrent sessions never pollute each other.
- **Path translation**: `FileMiddle` normalizes paths around every tool call — the agent/backend sees virtual paths (`/xxx`), tools receive the real session path on disk, and the `/te/{tid}` prefix is stripped from tool outputs so the model never "learns" internal paths.
- **Contextual directory injection**: the latest directory tree is injected to the model as a `ToolMessage` *only when* the workspace layout changes, saving tokens.
- **Skills per session**: at session start `content/skills` is copied into the workspace, and `SkillsMiddleware` loads skills from that session directory.
- **Auto-archive results**: `MinioMiddle` records the turn start time and, if files changed, zips the whole workspace, uploads it to the `agent-bucket`, and returns a `[点击下载](<url>)` hyperlink.

## Extending

- **New custom tool**: write it under `content/mytools/`, decorate with `@tool`, and add it to `AllAgent.my_tools()`.
- **New MCP server**: follow `content/mcps/` (`MultiServerMCPClient`) and merge the returned tools into the tool list.
- **New Sub-Agent**: follow `content/subagents/excel_agent.py`, return a dict of `name / description / system_prompt / tools / model`, and mount it in `get_subagents()`.
- **New middleware**: subclass `langchain.agents.middleware.AgentMiddleware` and order it in `my_middles()`.
- **New skill**: author `content/skills/<skill-name>/SKILL.md` following the deepagents skill spec (frontmatter description + workflow).

## Contribution

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/xxx`)
3. Commit your changes (clear commit messages)
4. Open a Pull Request

## License

To be added (no license file is currently declared in this repository).
