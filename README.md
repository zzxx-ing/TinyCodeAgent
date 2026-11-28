# TinyCodeAgent

> 基于 ReAct 范式的轻量代码智能体，带流式 Web 对话界面

本项目当前保留一套可直接运行的代码智能体实现：

- **ReAct Agent**：思考 → 行动 → 观察 → 总结的完整推理流程
- **代码检查工具**：基于 Tree-sitter 的语法错误检测
- **Web 聊天界面**：流式输出、代码块高亮、多轮上下文
- **对话记录**：左侧历史列表，自动持久化到本地
- **DeepSeek 接入**：兼容 OpenAI 接口，通过环境变量配置

## 🏗️ 项目结构

```
TinyCodeAgent/
├── 🤖 agent/
│   ├── agent.py                # ReAct Agent 核心
│   ├── agent_llm.py            # DeepSeek 模型封装（支持流式）
│   ├── tools.py                # 工具集合（代码检查、搜索）
│   ├── tree_sitter_parser.py   # Tree-sitter 代码解析
│   ├── web_app.py              # Web 界面 + 对话记录存储
│   └── test_agent.py           # 命令行示例
│
├── 📐 specs/                   # 项目规格说明
├── docs/                       # 相关文档
├── requirements.txt
└── README.md
```

## ✨ 核心特性

- 🤖 **ReAct 范式**：模型自主决定是否调用工具，并基于观察结果作答
- 🛠️ **代码检查**：支持 python、java、javascript、go、rust、c、cpp、sql、yaml 等语言
- 🌊 **流式输出**：逐 token 展示思考过程与最终回答
- 💬 **多轮对话**：对话历史保存到 `agent/data/conversations.json`
- 🗂️ **对话管理**：新建、切换、删除历史会话

## 🚀 快速开始

### 1. 安装依赖

```bash
git clone https://github.com/zzxx-ing/TinyCodeAgent.git
cd TinyCodeAgent
pip install -r requirements.txt
```

### 2. 配置模型

在项目根目录创建 `.env`：

```ini
DEEPSEEK_API_KEY=你的 DeepSeek Key
# 可选
# DEEPSEEK_BASE_URL=https://api.deepseek.com
# DEEPSEEK_MODEL=deepseek-chat
```

也可以直接设置环境变量 `DEEPSEEK_API_KEY`。

### 3. 运行

```bash
cd agent

python test_agent.py     # 命令行 ReAct Agent
python web_app.py        # Web 界面：http://127.0.0.1:8000
```

## 🔗 相关链接

- **原始项目**: [TinyRAG](https://github.com/datawhalechina/tiny-universe/tree/main/content/TinyRAG)
- **博客地址**: [代码里程碑](https://codemls.com)
- **技术交流**: 欢迎提交 Issue 和 PR

## 📚 历史文章

项目早期包含 RAG、LangGraph、评估系统等模块，相关构建过程记录在以下文章中（对应代码已移除）：

1. [手把手构建 TinyCodeRAG](https://codemls.com/articles/25-06-18-build-tiny-code-rag)
2. [从零开始搭建一个属于自己的 Agent](https://codemls.com/articles/25-06-28-build-tiny-agent)
3. [LangGraph 框架实践](https://codemls.com/articles/25-09-02-langgraph)
4. [Human-in-the-loop 与智能体安全控制](https://codemls.com/articles/25-09-08-human-in-the-loop)
5. [AI 辅助的 MVP 交付复盘](https://codemls.com/articles/25-09-15-ai-coding)
6. [Spec-Kit 工具实践](https://codemls.com/articles/25-10-20-spec-kit)

✨ **欢迎 Star / Fork / Issue！**
