# PersonOS

基于 Ontology 思想的个人知识-内容-产品操作系统。

> 本项目根据 `personal-knowledge-os-plan.md` 实现，主要调整：
> - 大模型使用 **Kimi (Moonshot AI)**
> - 输入端从简，使用 **命令行 CLI + REST API** 手动录入

---

## 项目结构

```
person-os/
├── ontology/          # 本体语义层（ObjectType + LinkType）
│   ├── models.py
│   ├── links.py
│   └── database.py
├── functions/         # 逻辑层
│   ├── scoring.py
│   ├── collisions.py
│   ├── insights.py
│   └── content.py
├── actions/           # 执行层
│   ├── capture.py
│   ├── produce.py
│   └── review.py
├── api/               # FastAPI REST API
│   └── routes.py
├── mcp_server/        # MCP Server
│   └── server.py
├── cli.py             # 命令行入口
├── config.py
├── requirements.txt
└── .env.example
```

---

## 快速开始

### 1. 安装依赖

```bash
cd person-os
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入你的 MOONSHOT_API_KEY
```

### 3. 初始化数据库

```bash
python cli.py init-db
```

### 4. 手动录入

常用命令：

```bash
# 捕捉想法
python cli.py capture-thought "如果个人知识库能自动发现思维碰撞会怎样" --energy 8 --type vision

# 捕捉外部信号
python cli.py capture-signal "Kimi 推出长文本新模型，支持 200k 上下文" --source "AI新闻"

# 添加信息源、概念、受众、决策
python cli.py add-source --name "AI深度周刊" --trust-level high --tags AI 产品
python cli.py add-concept --name "长文本模型" --definition "支持超长上下文的 LLM"
python cli.py add-audience --segment "独立开发者 25-35岁" \
  --pain-points "找不到产品方向" "内容选题枯竭" \
  --platforms "微信公众号" "Twitter/X"
python cli.py add-decision --decision "选择 Kimi 作为默认 LLM" --energy 7

# 更新 Thought 成熟度
python cli.py develop-thought <thought-id> --maturity developed

# 把证据结晶为 Insight
python cli.py crystallize "长文本能力会降低知识整理的门槛" \
  --thought-ids <thought-id-1> <thought-id-2> \
  --signal-ids <signal-id-1> \
  --confidence 0.7

# 查看思维碰撞、复盘、选题
python cli.py collisions
python cli.py review
python cli.py ideas

# 基于 Insight 推荐最合适的输出行动
python cli.py recommend <insight-id>

# 列出数据
python cli.py list thoughts --limit 10
python cli.py list signals
python cli.py list insights
```

### 5. 交互模式

```bash
python cli.py interactive
```

### 6. 启动 API

```bash
uvicorn api.routes:app --reload --port 8000
```

访问 http://127.0.0.1:8000/docs 查看接口文档。

### 7. 启动 MCP Server

```bash
python mcp_server/server.py
```

---

## 核心概念

| 实体 | 含义 |
|------|------|
| **Source** | 信息源（RSS/Newsletter/书籍/人） |
| **Signal** | 外部信息片段，自动评分并分流 |
| **Thought** | 个人原始想法，保留最初措辞 |
| **Insight** | Signal 与 Thought 碰撞后产生的洞察 |
| **Concept** | 长期积累的可教授概念 |
| **Content** | 基于 Insight 产出的内容作品 |
| **Product** | 基于 Insight 构想的产品 |
| **Audience** | 受众细分与痛点 |
| **DecisionLog** | 决策日志 |

---

## 设计原则

1. **捕捉 < 3 秒**：手动输入也足够简单，CLI 一行命令完成。
2. **处理延后**：原始想法先入库，后续再结晶、评分、碰撞。
3. **碰撞产生洞察**：系统主动发现 Thought 与 Signal 的语义相似与张力。
4. **LLM 辅助而非替代**：标题生成、角度建议、内容草稿、输出行动推荐由 Kimi 辅助。

## 输出行动推荐

针对每个 Insight，系统可以调用 Kimi 分析其证据、受众匹配度和现有产出，推荐最合适的下一步：

- `content`：写成文章/帖子/视频等
- `product`：包装成产品/课程/工具
- `concept`：沉淀为可教授的概念
- `research`：证据不足，继续收集 Signal/Thought
- `wait`：暂时搁置

CLI 用法：

```bash
python cli.py recommend <insight-id>
```

API 用法：

```bash
GET /insight/{insight_id}/recommend
```

---

## 注意事项

- **Embedding 优先使用 Kimi**：只要配置了 `MOONSHOT_API_KEY`，`functions/content.py` 中的 `embed_text()` 会自动调用 `moonshot-v1-embedding`。未配置或调用失败时回退到基于哈希的占位向量。
- **MOONSHOT_API_KEY**：调用 Kimi 生成标题、角度建议、内容草稿、Embedding 时需要；不配置时相关功能会回退到本地逻辑。

## 后续扩展

- [ ] Web Dashboard（Next.js）
- [ ] RSS 自动抓取 Source
- [ ] Obsidian 插件同步
- [ ] 真正 Embedding 模型替换当前占位实现
- [ ] 多平台发布 API


---

## Author & Contact

**MountainClimberJiwen** — 纪文

- 📧 Email: ljwscu@gmail.com
- 💬 WeChat: 扫码添加好友
  
  <img src="assets/wechat-contact-qr.jpg" width="200" alt="WeChat QR Code">

- 🐙 GitHub: [@MountainClimberJiwen](https://github.com/MountainClimberJiwen)

## Support This Project

如果这个项目对你有帮助，欢迎请我喝杯咖啡 ☕

**Buy Me a Coffee** 🍵

<img src="assets/payment-qr.jpg" width="200" alt="Support QR Code">

> "每一杯咖啡，都是对一个工程师深夜写代码的温柔慰藉。"
