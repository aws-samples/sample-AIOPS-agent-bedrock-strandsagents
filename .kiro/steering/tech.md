---
inclusion: always
---

# 技术栈

## 后端
- Python 3.10+
- FastAPI（ASGI Web 框架）
- Pydantic v2 数据模型与校验
- Boto3 用于所有 AWS 服务交互
- Strands Agents SDK 用于 AI Agent 编排（工具方法使用 `@tool` 装饰器）
- python-dotenv 加载环境变量
- uvicorn 作为 ASGI 服务器
- diagrams 库生成架构图

## 前端
- Vue 3（Composition API，使用 `<script setup>`）
- Element Plus UI 组件库
- Vue Flow 交互式拓扑图
- Vue I18n 国际化（中文/英文）
- Axios HTTP 请求
- Vite 5 构建工具
- marked 渲染 Markdown

## 存储
- 本地 JSON 文件存储在 `data/` 目录（默认）
- DynamoDB 作为可选后端（通过 `STORAGE_BACKEND` 环境变量配置）

## 测试
- pytest 后端测试框架
- unittest.mock 模拟 AWS 服务和 AI Agent
- 测试文件位于项目根目录 `tests/`

## 常用命令

```bash
# 安装后端依赖
pip install -r requirements.txt

# 安装前端依赖
cd frontend && npm install

# 启动后端（端口 8000）
uvicorn src.main:app --reload --port 8000

# 启动前端开发服务器（端口 3000，/api 代理到后端）
cd frontend && npm run dev

# 构建前端生产版本
cd frontend && npm run build

# 运行后端测试
pytest

# 运行指定测试文件
pytest tests/test_correlation_engine.py -v
```

## 环境配置
- 复制 `.env.example` 为 `.env` 并填入实际值
- LLM 提供商通过 `LLM_PROVIDER` 设置（bedrock | ollama | siliconflow）
- AWS 资源访问凭证使用标准 AWS 凭证链或环境变量
- Bedrock 凭证与资源访问凭证相互独立
- 运行时配置存储在 `data/config.json`（LLM 设置、SNS 主题等）
