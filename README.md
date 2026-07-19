# uClaw v4.0 - 王牌AI系统

U盘里的全功能AI工作站，六大王牌Agent协同工作。

## 快速启动

### 方法一：一键启动（推荐）
双击 `启动uClaw.bat` 即可自动启动并打开浏览器。

### 方法二：命令行启动
```bash
python ai_unified_bus/webui/web_server.py
```

启动后访问: http://127.0.0.1:7860

## 配置API密钥（必须）

系统需要配置至少一个大模型API密钥才能使用完整AI能力。

### 推荐：智谱AI GLM-4-Flash（完全免费）
1. 访问 https://open.bigmodel.cn 注册账号
2. 进入API密钥管理，创建新密钥
3. 在Web界面点击右上角 ⚙️ 设置按钮
4. 将密钥填入"zhipuai"字段并保存
5. 刷新页面即可使用

### 支持的模型提供商
| 提供商 | Key字段名 | 说明 |
|--------|-----------|------|
| 智谱AI | zhipuai | GLM-4-Flash免费，推荐 |
| DeepSeek | deepseek | 性价比高 |
| 阿里通义 | dashscope | 通义千问系列 |
| Anthropic | anthropic | Claude系列 |
| OpenAI | openai | GPT系列 |

## 六大王牌Agent

| Agent | 图标 | 擅长领域 |
|-------|------|----------|
| 智能路由 | 🧠 | 自动选择最合适的Agent |
| 全栈开发王 | 👑 | 写代码、开发项目、CLI工具、爬虫、从0到1交付 |
| 深度研究王 | 🔬 | 行业研究、分析报告、竞品调研、可行性分析 |
| 自动化王 | ⚡ | 批量处理、文件转换、数据整理、工作流编排 |
| 短剧王 | 🎬 | 短剧剧本、分镜设计、视频制作方案 |
| 设计王 | 🎨 | Logo/海报/UI设计、配色方案、HTML落地页 |
| 量化王 | 📈 | 股票分析、量化策略、回测系统、投资报告 |

## 核心功能

- **PERCV闭环执行**: Plan(规划) → Execute(执行) → Reflect(反思) → Correct(纠错) → Verify(验证)
- **27个内置工具**: 文件读写、代码执行、命令运行、网页抓取、AI生图、TTS、视频处理、股票分析、配色生成等
- **流式进度展示**: SSE实时推送任务执行进度，每一步都可见
- **语义缓存**: 相似问题自动命中缓存，节省Token
- **智能模型路由**: 免费模型优先，自动故障转移
- **会话历史**: SQLite持久化存储聊天记录
- **零外部依赖**: Web服务器仅用Python标准库，无需安装Flask/FastAPI

## 目录结构

```
uClaw_Udisk/
├── 启动uClaw.bat              # 一键启动脚本
├── README.md                   # 本文件
├── config_center/              # 配置中心
│   ├── api-keys-active.json    # API密钥（在此配置）
│   ├── global_token_ultimate.json  # 模型路由配置
│   └── mcp_bus_config.json     # MCP工具总线配置
├── ai_unified_bus/             # 核心系统
│   ├── core/                   # 核心引擎
│   │   ├── uclaw_engine.py     # 主引擎
│   │   ├── llm_connector.py    # LLM连接器（含缓存/路由）
│   │   ├── tool_bus.py         # 工具总线（27个工具）
│   │   ├── think_engine.py     # PERCV思考引擎
│   │   └── agents.py           # 六大王牌Agent
│   ├── webui/                  # Web界面
│   │   ├── web_server.py       # HTTP服务器
│   │   └── webui/index.html    # 前端页面
│   ├── king_tools/             # 扩展工具（生图/TTS/视频/量化/设计）
│   ├── crypto/                 # 加密模块
│   └── runtime/                # 便携运行时管理
├── cache_pool/                 # 缓存目录
├── memory_store/               # 记忆和会话存储
└── workspace/                  # 工作目录（生成文件存放于此）
```

## 使用技巧

1. **简单对话**: 直接输入问题，系统会用快速模式回复
2. **复杂任务**: 明确描述需求（如"写一个Python爬虫"、"研究AI Agent行业"），系统会自动路由到对应王牌Agent并执行完整PERCV闭环
3. **指定Agent**: 点击顶部Agent标签可手动选择处理任务的Agent
4. **查看进度**: 复杂任务执行时会实时显示每一步的进度和结果
5. **生成文件**: 任务完成后，生成的文件会在回复中列出，可直接点击查看

## 系统要求

- Python 3.8+
- 现代浏览器（Chrome/Edge/Firefox）
- 网络连接（用于调用大模型API）

## 故障排除

**Q: 启动后显示"引擎未就绪"**
A: 请配置API密钥后刷新页面。

**Q: 点击发送没有反应**
A: 检查浏览器控制台是否有错误，确认API密钥已正确配置。

**Q: 工具执行失败**
A: 部分工具（如视频处理、AI生图）需要额外依赖，核心工具（文件读写、代码执行）无需额外依赖即可使用。
