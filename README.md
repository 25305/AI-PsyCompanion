# AI 心理咨询与情感陪伴助手（ai-emotion-companion）

面向高校学生的 AI 心理陪伴与情绪管理平台：支持流式对话陪伴、情绪日记与情绪趋势分析、心理资源库与 RAG 知识检索、CBT 呼吸练习、收藏与提醒，以及面向咨询师/管理员的后台管理。

> 本项目为高校综合实训项目骨架：结构完整、可启动、可并行开发。业务细节以 `TODO` 标记，按分工继续实现。

## 技术栈

| 层次 | 技术 |
| --- | --- |
| 后端 | Python 3.10+、FastAPI、SQLAlchemy 2.x、Pydantic v2、MySQL 8.0、pytest |
| 前端 | Vue 3、Vite、TypeScript、Element Plus、Pinia、Vue Router、Axios、ECharts |
| AI 能力 | OpenAI 兼容大模型接口（可配置 base_url）、Embedding 检索、Agent 工具调用、SSE 流式输出 |

端口约定：后端 `8000`、前端 `5173`、MySQL `3306`；数据库名 `emotion_companion`，字符集 `utf8mb4`。

## 目录结构

```text
ai-emotion-companion/
├─ backend/                 # FastAPI 后端
│  ├─ app/
│  │  ├─ core/              # 配置、安全、异常、日志、统一响应
│  │  ├─ db/                # 声明式基类、引擎与会话
│  │  ├─ api/v1/            # 路由（仅参数接收 + 鉴权 + 调用 Service）
│  │  ├─ schemas/           # Pydantic 请求/响应模型
│  │  ├─ models/            # SQLAlchemy 数据模型（12 张表）
│  │  ├─ repositories/      # 数据访问层（参数绑定查询）
│  │  ├─ services/          # 业务规则与事务边界
│  │  ├─ agents/            # 陪伴 Agent、工具注册、提示词
│  │  ├─ rag/               # 知识库读取/清洗/切分/向量化/检索/评估
│  │  └─ voice/             # TTS 与音频流
│  ├─ scripts/              # 初始化库、种子数据、知识导入、重建索引
│  └─ tests/                # unit / integration / rag
├─ frontend/                # Vue 3 前端
│  └─ src/                  # api、types、router、stores、layouts、views、components
├─ database/                # init.sql、seed.sql、knowledge/(raw|processed)
└─ .github/                 # PR 模板
```

## 三人分工边界

| 角色 | 负责目录 | 说明 |
| --- | --- | --- |
| 后端对话与 Agent | `backend/app/services/`、`backend/app/agents/`、`backend/app/voice/` | 模型调用、SSE 流式回复、Agent 工具 |
| 前端页面 | `frontend/src/` | 页面、组件、状态管理、图表 |
| 数据库与 RAG | `backend/app/models/`、`schemas/`、`repositories/`、`rag/`、`database/`、`scripts/` | 表结构、数据访问、知识库 |

共同约定：目录名、文件名、接口路径不得随意变更；接口改动必须同时更新 `schemas/`、`frontend/src/types/` 与 `database/init.sql`。

## 环境要求

- Python 3.10+
- Node.js 18+（建议 20 LTS）
- MySQL 8.0

## 快速开始

### 1. 数据库初始化

```powershell
# Windows PowerShell
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS emotion_companion DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;"
mysql -u root -p emotion_companion < database/init.sql
mysql -u root -p emotion_companion < database/seed.sql
```

```bash
# macOS / Linux
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS emotion_companion DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;"
mysql -u root -p emotion_companion < database/init.sql
mysql -u root -p emotion_companion < database/seed.sql
```

> `init.sql` 内只建表；建库语句以注释形式给出，便于在已有库中直接执行。

### 2. 后端启动

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env    # 然后按需修改 DATABASE_URL / MODEL_API_KEY 等
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```bash
# macOS / Linux
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- 健康检查：<http://127.0.0.1:8000/health> 、<http://127.0.0.1:8000/api/v1/health>
- 接口文档：<http://127.0.0.1:8000/docs>

### 3. 前端启动

```powershell
cd frontend
npm install
npm run dev
```

访问 <http://127.0.0.1:5173>，开发服务器已将 `/api` 代理到 `http://127.0.0.1:8000`。

### 4. 可选脚本

```powershell
cd backend
python -m scripts.init_db            # 按模型建表（等价于执行 init.sql）
python -m scripts.seed_db            # 写入管理员/咨询师/学生与示例资源
python -m scripts.ingest_knowledge   # 导入 database/knowledge/raw 下的知识文件
python -m scripts.rebuild_knowledge_index  # 重建切片与向量
```

### 5. 测试

```powershell
cd backend
pytest                    # 全部用例
pytest tests/unit -q      # 仅单元测试
```

```bash
# macOS / Linux
cd backend && pytest
```

测试默认使用 SQLite 内存库，不依赖真实 MySQL；未配置模型密钥时相关用例会自动跳过。

## 接口约定

1. 统一前缀 `/api/v1`，成功响应 `{"code":0,"message":"success","data":...}`。
2. 列表响应 `{"code":0,"message":"success","data":{"list":[],"total":0,"page":1,"pageSize":10}}`，`page` 从 1 开始。
3. 鉴权：`Authorization: Bearer <token>`，由 `POST /api/v1/auth/login` 签发。
4. 时间统一 ISO 8601 字符串。
5. SSE 事件：`delta`（`content`）、`tool`（`name`、`status`、`message`）、`ref`（`title`、`content`、`score`、`source`）、`done`（`conversationId`、`messageId`）、`error`（`code`、`message`）。
6. 所有用户端查询按当前登录用户过滤；管理端接口在服务端校验管理员角色。

## 常见问题

**Q：没有配置 `MODEL_API_KEY` 能否启动？**
可以。服务、健康检查、登录、日记等基础接口均可正常运行，仅对话、Embedding、TTS 能力会返回 `50002 AI 服务未配置`。

**Q：本地没有 MySQL 怎么办？**
把 `backend/.env` 中 `DATABASE_URL` 改为 `sqlite+pysqlite:///./dev.db` 即可先跑通后端（生产与提交仍以 MySQL 为准）。

**Q：`pip install passlib` 报 bcrypt 版本告警？**
`requirements.txt` 已固定 `bcrypt==4.0.1` 以兼容 `passlib[bcrypt]`，请勿随意升级。

**Q：前端请求 401 后一直跳登录页？**
登录态存于 `localStorage`，`api/http.ts` 在 401 时会清理登录态并跳转 `/login`；请确认后端 `JWT_SECRET` 未在重启间变化。

**Q：PowerShell 激活虚拟环境提示禁止运行脚本？**
执行 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` 后重试。

## 提交前检查

- 不提交 `.env`、虚拟环境、`node_modules`、`dist`、日志、上传文件与音频。
- 不提交真实 API Key、数据库密码与真实心理咨询记录。
- 提交前本地执行 `pytest` 与 `npm run build` 确认可用。
