# 提示词测试平台 (Prompt Testing Platform)

这是一个用于测试和比对不同大语言模型 (LLM) 提示词效果的平台。它支持多种模型接入，并提供直观的界面来进行对比和调优。

## 主要功能

*   **多模型支持**: 支持接入各种格式的 LLM，包括常见的 OpenAI (chat/response 格式)、Gemini 和 Anthropic。
*   **多模型并发测试**: 前端支持同时选择多个模型进行测试，直观对比不同模型的生成效果。
*   **灵活的参数配置**: 提供温度 (Temperature)、Top-P 及思考模式 (如适用) 的自定义调整，配置将覆盖模型默认设置。
*   **对话管理**: 支持随意修改对话内容，包括系统提示词、用户输入和助手回复，并支持从任何节点重新生成 (不覆盖历史对话)。
*   **数据管理**: 支持保存对话历史及测试集。
*   **评测对比功能**: 支持选择不同数据集和模型进行测试，可选择生成并对比每一条回复或仅对比最后一条回复。
*   **账户系统**: 基于 JWT 的安全认证体系。

## 技术栈

*   **后端**: FastAPI, Uvicorn, aiosqlite, PyJWT, Cryptography
*   **前端**: Vue/React (基于 Vite 构建)
*   **数据库**: SQLite (默认存储在 `data` 目录下)

## 快速开始

### 1. 安装依赖

请确保已安装 Python 环境 (推荐 3.9+)。

```bash
pip install -r requirements.txt
```

### 2. 前端构建

如果对前端代码有修改，需要通过 npm 重新构建：

```bash
cd frontend
npm install
npm run build
```

*(注意：前端修改后记得要 build，否则不生效，项目使用后端托管前端代码。)*

### 3. 启动服务

在项目根目录下运行 `main.py` 启动后端服务：

```bash
python main.py
```

服务启动后，在浏览器中访问 `http://127.0.0.1:8766`。

## 目录结构

*   `backend/`: 后端核心代码。
*   `frontend/`: 前端核心代码 (通过 Vite 构建)。
*   `data/`: 运行时生成的数据文件，包含 SQLite 数据库及自动生成的加密密钥。
*   `config.py`: 项目配置文件。
*   `main.py`: 后端服务启动入口。
*   `requirements.txt`: Python 依赖列表。
