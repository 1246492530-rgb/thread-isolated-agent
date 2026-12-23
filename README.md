# all_agent

> 基于 [LangGraph](https://www.langchain.com/langgraph) + [deepagents](https://github.com/langchain-ai/deepagents) 构建的通用智能体（All-in-one Agent），具备办公文档读写、图文生成、联网搜索、Excel 处理与行政办公技能，并作为 LangGraph Server 提供 HTTP 服务。

## 项目简介

`all_agent` 是一个“通用智能体”应用：主 Agent（deepagent）使用中文与用户对话，可根据任务自动调度内置工具、MCP 服务与子代理（Sub-Agent），并借助 **Skills** 与**中间件（Middleware）**完成各类办公与数据分析任务。

项目以 `LangGraph` 的 `thread_id` 作为**会话单元**，为每个会话提供**隔离的文件工作区**（虚拟文件系统 `/te/{thread_id}`），会话结束时会自动把本会话生成/修改的文件打包上传到 **MinIO** 并回传下载链接。

### 核心能力

- 📄 **办公文档读写**
  - `get_file_content`：借助 MarkItDown 读取 ppt / doc / xls / pdf / 图片等文件内容；
  - `convert_file`：借助 Pandoc + XeLaTeX 进行格式转换（md / docx / pptx / pdf / html …），支持中文排版；推荐“先写 Markdown，再转成目标格式”。
- 🖼️ **多模态**
  - `read_image`：调用 VLM（视觉大模型）描述 / 理解图片；
  - `generate_image`：文生图、图生图（参考图）能力（默认 SiliconFlow Kolors 模型）。
- 🌐 **联网搜索**：通过 Tavily 官方 MCP（streamable_http）接入实时搜索。
- 📊 **Excel 任务**：主 Agent 将 Excel / 数据处理任务**委托给 `excel-agent` 子代理**，该子代理通过 `excel-mcp-server`（uvx / stdio）操作电子表格（可用开关 `USE_EXCEL` 控制是否启用）。
- 🛠️ **技能（Skills）**：内置行政办公技能，按需加载到会话工作区：
  - `data-analysis` —— 结构化业务数据分析（Excel/CSV → 结论或报告）；
  - `file-archive` —— 行政文件分类、整理与归档；
  - `meeting-minutes` —— 会议纪要整理与生成；
  - `official-document` —— 公文、通知、公告等正式文书写作。
- 🔧 **运行终端命令**：Agent 可在**会话隔离目录**内执行命令（路径自动重写）。
- 🚀 **结果交付**：自动将本会话产物打包上传 MinIO 并返回下载链接。

## 软件架构

```
用户 / LangGraph Client（可携带 base64 上传文件）
        │
        ▼
   AllAgent（create_deep_agent，deepagents）
   ├─ Model   : ChatOpenAI（OpenAI 兼容接口，配置 BASE_LLM）
   ├─ Backend : ThreadIsolatedBackend
   │            按 thread_id 隔离的虚拟文件系统（/te/{thread_id}）
   ├─ Middleware（按序执行）
   │   ├─ FileMiddle        处理用户上传、把 skills 复制进工作区、
   │   │                    目录树变化时注入上下文、虚拟/真实路径互转
   │   ├─ MinioMiddle       回合结束且文件有更新时，打包上传 MinIO 并返回下载链接
   │   ├─ anti_rate_limit   触发限流时自动重试（3 次 × 90s）
   │   ├─ ExecuteMiddle     run_command 终端工具（cwd = 会话工作目录）
   │   └─ SkillsMiddleware  加载工作区 skills 目录中的技能
   ├─ Tools  : get_current_time / run_command / get_file_content
   │          / convert_file / read_image / generate_image
   │          / Tavily MCP 搜索工具
   └─ Subagents : excel-agent（USE_EXCEL=true 时挂载）
                    └─ excel-mcp-server（uvx，stdio）
```

### 目录结构

```
├── main.py                  # 入口：暴露 agent 图（langgraph.json / LangServe 引用）
├── langgraph.json           # LangGraph Server 配置（graphs.agent = main.py:agent）
├── Dockerfile               # 打包为 LangGraph API 服务镜像
├── requirements.txt         # Python 依赖
├── .env / .env.example      # 环境配置（.env 已被 git 忽略，勿提交密钥）
├── base/
│   └── config.py            # 全局配置（读取环境变量）
├── conn/                    # 外部服务连接层
│   ├── llm.py               # get_llm（文本）/ get_vlm（视觉）
│   ├── gen_img.py           # 生图 REST API
│   └── minio_conn.py        # MinIO 客户端封装（建桶/上传/下载/下载链接）
├── content/
│   ├── all_agent.py         # 主 Agent 组装（提示词、工具、中间件、子代理）
│   ├── skills/              # 技能源目录（运行前会复制到会话工作区）
│   ├── subagents/
│   │   └── excel_agent.py   # Excel 子代理定义
│   ├── mcps/                # MCP 客户端（Tavily 搜索、excel-mcp-server）
│   ├── mybackend/
│   │   └── runtime_util.py  # 会话运行时：线程目录、ThreadIsolatedBackend
│   ├── middleware/          # Agent 中间件（文件/上传、MinIO、限流、命令执行）
│   └── mytools/             # 自定义工具（读文档/写文档/VLM/生图/通用）
└── utils/                   # 工具库
    ├── doc_utils/           # markitdown、base64、目录/文件、zip 工具
    ├── general_utils/       # 下载、日志、平台判断
    └── langchain_utils/     # 流式输出、图保存等
```

## 环境要求

运行前需要准备以下**外部服务 / 依赖**（均可通过环境变量配置）：

| 依赖 | 用途 | 说明 |
| --- | --- | --- |
| OpenAI 兼容的 LLM 接口 | 对话 / 推理 | `MODEL_API_BASE_URL` + `OPENAI_API_KEY` + `BASE_LLM`（示例为小米 MiMo 兼容端点） |
| 视觉模型（VLM） | 读图 | `BASE_VLM`，走同一兼容端点 |
| 生图 API | 文生图 / 图生图 | 示例使用 SiliconFlow Kolors（`IMAGE_MODEL`），鉴权复用 `OPENAI_API_KEY` |
| Tavily | 联网搜索 | `TAVILY_SEARCH_KEY` |
| MinIO | 结果文件存储与交付 | `MINIO_*`（默认 `localhost:9000`，bucket `agent-bucket`） |
| `uv` / `uvx` | 拉起 excel-mcp-server | 仅启用 Excel 时需要 |
| Pandoc + XeLaTeX + CJK 字体 | 文档转换 / PDF 生成 | 本地运行需自行安装；Dockerfile 已内置（TeXLive 中文套件） |

> Python 3.11+（Docker 镜像基于 `langchain/langgraph-api:3.11`）。

## 安装与运行

### 1. 配置环境变量

复制 `.env.example` 为 `.env` 并填写真实密钥（`OPENAI_API_KEY`、`TAVILY_SEARCH_KEY`、`MINIO_*` 等）：

```bash
cp .env.example .env
```

关键变量一览：

| 变量 | 说明 | 示例 |
| --- | --- | --- |
| `OPENAI_API_KEY` | LLM / 生图鉴权密钥 | `sk-...` |
| `MODEL_API_BASE_URL` | OpenAI 兼容接口地址 | `https://api.xiaomimimo.com/v1` |
| `BASE_LLM` | 文本模型名 | `mimo-v2.5-pro` |
| `BASE_VLM` | 视觉模型名 | `mimo-v2.5` |
| `IMAGE_MODEL` | 生图模型名 | `Kwai-Kolors/Kolors` |
| `TAVILY_SEARCH_KEY` | Tavily 搜索密钥 | `tvly-...` |
| `HOST_IP` / `MINIO_PORT` | MinIO 服务地址 | `localhost` / `9000` |
| `MINIO_ACCESS_KEY` / `MINIO_SECRET_KEY` | MinIO 账号 | `minio` / `minio123` |
| `USE_EXCEL` | 是否启用 Excel 子代理 | `true` / `false` |
| `LANGSMITH_API_KEY` | （可选）LangSmith 追踪 | `lsv2_...` |

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

启用 Excel 子代理还需安装 `uv`（提供 `uvx`）并确保可拉取 `excel-mcp-server`。

### 3. 本地运行

- **交互式命令行（调试）**

  ```bash
  python -m content.all_agent
  ```

  输入 `exit` 退出。

- **以 LangGraph Server 运行（提供 HTTP 接口）**

  ```bash
  langgraph dev   # 读取 langgraph.json，暴露 /ok、/docs 等接口
  ```

  生产环境可参照 `Dockerfile` 构建镜像并部署到 LangGraph Platform。

> 用户上传文件以 base64 形式放在请求状态的 `upload_files` 字段（`data` + `metadata.filename`），`FileMiddle` 会在会话开始时解码写入工作区。

## 关键机制

- **会话文件隔离**：`ThreadIsolatedBackend` 依据 `thread_id` 懒加载各自的 `FilesystemBackend`（根目录 `/te/{thread_id}`，虚拟路径模式），避免多会话互相污染。
- **路径翻译**：`FileMiddle` 在工具调用前后统一处理路径——Agent/后端所见为虚拟路径（`/xxx`），真实工具落盘前翻译为会话真实路径，并把工具返回内容中的 `/te/{tid}` 前缀剥离，防止模型“记住”内部路径。
- **目录上下文注入**：仅当会话工作区目录结构发生变化时，才把最新目录树以 `ToolMessage` 注入给模型，减少无效 token。
- **Skills 按会话加载**：每次会话开始把 `content/skills` 复制进工作区，由 `SkillsMiddleware` 从该会话目录加载技能。
- **结果自动归档**：`MinioMiddle` 记录回合开始时间，结束时若检测到文件有更新，则将整个工作区打包为 zip 上传 `agent-bucket`，返回 `[点击下载](<url>)` 超链接。

## 扩展指南

- **新增自定义工具**：在 `content/mytools/` 中编写，用 `@tool` 装饰器定义并加入 `AllAgent.my_tools()`。
- **新增 MCP 服务**：参照 `content/mcps/` 中的写法（`MultiServerMCPClient`），把返回的工具并入工具列表。
- **新增子代理**：参照 `content/subagents/excel_agent.py`，返回包含 `name / description / system_prompt / tools / model` 的字典，在 `get_subagents()` 中挂载。
- **新增中间件**：继承 `langchain.agents.middleware.AgentMiddleware`，在 `my_middles()` 中调整顺序。
- **新增技能**：在 `content/skills/<skill-name>/SKILL.md` 中按 deepagents 技能规范编写描述与流程。

## 参与贡献

1. Fork 本仓库
2. 新建功能分支（`git checkout -b feature/xxx`）
3. 提交代码（遵循清晰的提交信息）
4. 发起 Pull Request

## 许可证

待补充（当前仓库未声明开源许可证，如有需要请在 LICENSE 中补充）。
