# RAG 企业知识库问答系统

基于 RAG (Retrieval-Augmented Generation) 的企业级知识库问答系统，支持上传 PDF/Word/网页文档，自动切片、向量化存储，用户提问后通过 **混合检索 + Cross-Encoder 重排序** 精准召回相关片段，再由 LLM 生成回答。内置 Redis 缓存加速和 RAGAS 评估体系。

## 技术栈

| 模块 | 技术 |
|------|------|
| 后端 | FastAPI + Python 3.12 |
| 前端 | Vue 3 + Vite + Element Plus |
| LLM | Ollama (deepseek-r1:1.5b) |
| Embedding | Ollama (nomic-embed-text) |
| 重排序 | Cross-Encoder (BAAI/bge-reranker-v2-m3) |
| 向量数据库 | ChromaDB |
| 关系数据库 | MySQL 8.0 |
| 缓存 | Redis 7 |
| 评估 | RAGAS |
| 容器化 | Docker Compose |

## 核心功能

- **文档管理**：上传 PDF/DOCX/HTML/TXT，自动解析、切片、向量化 + BM25 索引构建
- **知识库管理**：创建多个独立知识库，每个知识库独立向量空间
- **混合检索**：Dense 向量检索（语义）+ BM25 检索（关键词），通过 RRF 融合排序
- **Cross-Encoder 重排序**：召回 20 条候选后，用 Cross-Encoder 精排取 Top 3 给 LLM，大幅降低幻觉
- **Redis 缓存**：高频问题答案缓存，响应时间从 ~3s 降至 ~200ms，文档变更时自动失效
- **RAG 问答**：基于检索增强生成，回答时附带来源引用（文件名、分数、检索方式）
- **流式输出**：SSE 实时逐 token 推送，打字机效果，连接中断时仍保证消息持久化
- **对话历史**：多轮对话，支持上下文记忆，历史记录完整保存用户问题和 AI 回答
- **RAGAS 评估**：自动生成测试集，量化评估 context_precision / context_recall / faithfulness / answer_relevancy
- **用户认证**：JWT Token 鉴权

## 系统架构

```
                        ┌─────────────┐
                        │  Redis 缓存  │
                        │ (高频问答缓存) │
                        └──────┬──────┘
                               │ 命中？→ 直接返回 (~200ms)
                               │ 未命中 ↓
用户提问 → 问题向量化 ──┬── Dense 向量检索 (Top 20) ──┐
                       │                              │
                       └── BM25 关键词检索 (Top 10) ──┤
                                                      │
                                              RRF 融合排序 (Top 20)
                                                      │
                                           Cross-Encoder 精排 (Top 3)
                                                      │
                                           构建增强 Prompt → LLM 流式生成
                                                      │
                                              写入 Redis 缓存 + 保存到 DB
```

## 快速开始

### 1. 环境准备

```bash
# 安装 Ollama (如未安装)
# https://ollama.ai

# 拉取所需模型
ollama pull deepseek-r1:1.5b
ollama pull nomic-embed-text

# 用 Navicat 执行 init.sql 创建数据库

# 启动 Redis（Docker 方式）
docker run -d --name redis -p 6379:6379 redis:7-alpine --maxmemory 256mb --maxmemory-policy allkeys-lru
```

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

> Cross-Encoder 模型（BAAI/bge-reranker-v2-m3，~1.1GB）在首次问答时自动从 HuggingFace 下载。
> 国内用户可设置镜像加速：`set HF_ENDPOINT=https://hf-mirror.com`
> 如果模型下载失败，系统自动降级为 Bi-Encoder 重排序，功能完全正常。

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

### 4. 访问

打开浏览器访问 http://localhost:5173

## 项目结构

```
├── init.sql                    # 数据库初始化脚本
├── docker-compose.yml          # Docker 部署配置（含 Redis）
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── main.py             # 应用入口 + 健康检查
│   │   ├── config.py           # 配置管理（含 Redis 配置）
│   │   ├── database.py         # 数据库连接
│   │   ├── models/             # ORM 模型
│   │   ├── schemas/            # 请求/响应模型
│   │   ├── routers/            # API 路由
│   │   ├── services/           # 业务逻辑
│   │   │   ├── rag_service.py              # RAG 管线主流程
│   │   │   ├── vector_service.py           # Dense 向量检索
│   │   │   ├── bm25_service.py             # BM25 关键词检索
│   │   │   ├── reranker_service.py         # RRF 融合排序 + Bi-Encoder 重排
│   │   │   ├── cross_encoder_reranker.py   # Cross-Encoder 精排（三级降级）
│   │   │   ├── cache_service.py            # Redis 缓存服务
│   │   │   ├── llm_service.py              # LLM 调用（Ollama）
│   │   │   ├── document_service.py         # 文档解析与管理
│   │   │   └── ...
│   │   └── utils/              # 工具函数
│   ├── evaluation/             # RAGAS 评估体系
│   │   ├── ragas_adapters.py       # Ollama LLM/Embedding 适配器
│   │   ├── generate_testset.py     # 自动生成测试集
│   │   └── run_evaluation.py       # 运行评估（4 项指标）
│   ├── tests/                  # 单元测试（73 个用例）
│   └── requirements.txt
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── api/                # API 请求封装（含 SSE 流式处理）
│   │   ├── stores/             # Pinia 状态管理
│   │   ├── views/              # 页面组件
│   │   └── router/             # 路由配置
│   └── vite.config.js          # Vite 配置（含 SSE 超时优化）
└── data/                       # 本地数据目录
    ├── chroma_db/              # ChromaDB 向量数据
    └── uploads/                # 上传的文件
```

## RAG 流程详解

### 文档入库

```
上传文档 → 文件解析 → 文本切片(500字符, 50重叠) → Embedding 向量化 → Chroma 存储
                                                → BM25 索引构建
                                                → 清除 Redis 缓存
```

### 问答检索

```
用户提问 → Embedding 向量化
         ├── Dense 向量检索 (Chroma, Top 20) ──┐
         └── BM25 关键词检索 (Top 10) ──────────┤
                                                ↓
                                    RRF 融合排序 (k=60, Top 20)
                                                ↓
                                    Cross-Encoder 精排 (Top 3)
                                                ↓
                                    构建增强 Prompt → LLM 流式生成
                                                ↓
                                    写入 Redis 缓存 + 保存对话到 DB
```

### Cross-Encoder 降级链

```
BAAI/bge-reranker-v2-m3 (中文, ~1.1GB)
        ↓ 加载失败
BAAI/bge-reranker-base (多语言, ~278MB)
        ↓ 加载失败
Bi-Encoder 余弦相似度 (已有的 Embedding 模型)
```

### Redis 缓存策略

- **缓存键**：`rag_cache:{sha256(kb_id + normalized_question)}`
- **缓存值**：`{"answer": "...", "sources": [...]}`
- **TTL**：可配置，默认 1 小时
- **失效**：文档上传/删除时通过 `kb_index:{kb_id}` 二级索引批量清除
- **降级**：Redis 不可用时所有操作静默跳过，走完整 RAG 流程

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/register | 用户注册 |
| POST | /api/auth/login | 用户登录 |
| GET | /api/knowledge-bases | 知识库列表 |
| POST | /api/knowledge-bases | 创建知识库 |
| POST | /api/documents/upload | 上传文档 |
| GET | /api/documents/{kb_id} | 文档列表 |
| DELETE | /api/documents/{id} | 删除文档 |
| POST | /api/chat | RAG 问答 (SSE 流式) |
| GET | /api/conversations | 对话列表 |
| GET | /api/conversations/{id}/messages | 消息列表 |
| GET | /api/health | 系统健康检查（含缓存/重排状态） |

## 评估体系

```bash
cd backend

# 1. 自动生成测试集（从知识库文档中采样生成 QA 对）
python -m evaluation.generate_testset --kb_id 2 --num_samples 20

# 2. 运行 RAGAS 评估
python -m evaluation.run_evaluation --kb_id 2
```

评估指标：

| 指标 | 含义 |
|------|------|
| context_precision | 检索的上下文是否精准匹配问题 |
| context_recall | 检索结果是否覆盖了所有相关信息 |
| faithfulness | 生成的回答是否忠实于检索到的上下文 |
| answer_relevancy | 生成的回答是否与问题相关 |

## 单元测试

```bash
cd backend
python -m pytest tests/ -v
```

共 73 个测试用例，覆盖 BM25、向量检索、RRF 融合、Cross-Encoder、Redis 缓存、RAGAS 评估、文档解析等模块。

## Docker 部署

```bash
# 包含 MySQL、Redis、后端、前端
docker-compose up -d
```

## 配置说明

在 `backend/.env` 中可配置以下参数：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| LLM_MODEL | deepseek-r1:1.5b | Ollama LLM 模型 |
| EMBEDDING_MODEL | nomic-embed-text | Ollama Embedding 模型 |
| OLLAMA_BASE_URL | http://localhost:11434 | Ollama 服务地址 |
| REDIS_URL | redis://localhost:6379/0 | Redis 连接地址 |
| REDIS_CACHE_TTL | 3600 | 缓存过期时间（秒） |
| REDIS_CACHE_ENABLED | True | 缓存总开关 |
