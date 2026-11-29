# 📝 briefing-tool — 国企办公室公文 / 简报 AI 生成工具

> 输入关键词或通知事项，自动匹配模板库并生成符合国企公文规范的初稿，一键导出 Word

![Python](https://img.shields.io/badge/Python-3.10+-3776ab?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003b57?style=flat-square&logo=sqlite&logoColor=white)
![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek-4d6bfe?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## 🎯 这个项目解决什么问题

国企办公室、行政、党建条线的文员，每天要写大量**格式高度固定、内容重复度很高**的材料：
通知、会议纪要、情况汇报、请示、函、工作简报、领导讲话稿……

这个项目源于我在**张江集团办公室的真实实习调研**，痛点很具体：

| 痛点 | 说明 |
|---|---|
| 格式严苛 | 层次序号「一、」「（一）」「1.」不能乱，落款、日期、称呼有固定位置 |
| 重复劳动 | 同类材料反复起草，历史范文散落在各处，新人找不到也不敢直接用 |
| 措辞门槛 | 用语必须正式、严谨、得体，避免口语化和情绪化表达，新人上手慢 |
| 文风一致性 | 每个单位有自己的行文习惯，通用 AI 写作工具生成出来的东西「不像我们单位写的」 |

**briefing-tool 的思路**：把单位自己的历史范文变成模板库，让 LLM 先学习模板的语气、句式、
段落结构，再生成贴合**本单位文风**的初稿。

不是做一个通用 AI 写作助手，而是做「你们单位怎么写，它就怎么写」。

---

## ✨ 核心能力

| 能力 | 说明 |
|---|---|
| 🎯 **双入口生成** | 支持「关键词」和「通知事项」两种输入，可单用也可同时提供，二者都为空时返回 400 |
| 🧠 **LLM 模板自动匹配** | `match_template()` 让 DeepSeek 根据主题语义从模板库中选出最贴合的公文类型，不需要用户手动挑 |
| ✍️ **风格一致性生成** | System Prompt 强约束五条规则：格式规范、措辞得体、忠于输入、参考模板、完整输出 |
| 🚫 **防幻觉设计** | 明确要求不编造具体数据、人名、日期；不确定的内容用「×××」占位，交由人工填写 |
| 📄 **Word 导出** | `export_docx()` 用 python-docx 生成 .docx，含标题、正文层次、落款排版 |
| 📚 **模板库管理** | 模板增删查改，每条模板含 title / category / content / summary 四字段 |
| 🕘 **历史记录** | 全部生成结果入库（含匹配到的模板 ID），可回看、可重新导出、可删除 |
| 🔐 **密钥隔离** | API Key 走 `.env` + python-dotenv，显式指定路径避免工作目录差异导致读取失败 |
| 🩺 **启动自检** | 启动时打印 .env 路径与 Key 状态，Key 未配置或仍为默认值时告警 |

---

## 🏗️ 架构

```mermaid
flowchart TD
    U["用户输入<br/>关键词 / 通知事项"] --> F["Flask Web 表单<br/>templates/index.html"]
    F -->|POST /api/generate| A["app.py 路由层"]
    A --> M["match_template()<br/>LLM 语义匹配模板"]
    M --> DB[("SQLite<br/>templates 表")]
    DB --> M
    M --> G["generate_article()<br/>DeepSeek 生成初稿"]
    G --> P["System Prompt<br/>公文规范 5 条约束<br/>temperature=0.4"]
    P --> G
    G --> H[("SQLite<br/>history 表")]
    G --> R["结果页<br/>/result/&lt;history_id&gt;"]
    R -->|GET /api/result/&lt;id&gt;/docx| D["export_docx()<br/>python-docx"]
    D --> W["📄 .docx 下载"]
```

**两阶段 LLM 调用**是这个项目的核心设计：第一次调用做**模板选择**（分类任务），
第二次调用带着选中模板的全文做**风格化生成**（写作任务）。
把「选哪种公文」和「怎么写这篇公文」拆成两步，比一次性让模型自由发挥稳定得多。

---

## 📂 项目结构

```
briefing-tool/
├── app.py                      Flask 应用入口，12 条路由（3 页面 + 9 API）
├── run.py                      启动脚本（port 5000, debug）
├── config.py                   配置：DeepSeek / 数据库路径 / 生成参数 / 启动自检
├── init_db.py                  建表 + 写入内置示例模板（冷启动）
├── models.py                   SQLite 数据访问层：templates 表 + history 表
├── services/
│   └── ai_writer.py            match_template / generate_article / export_docx
├── templates/                  Jinja2 页面模板
│   ├── base.html               布局基类
│   ├── index.html              生成表单（首页）
│   ├── result.html             生成结果页
│   ├── history.html            历史记录页
│   └── templates_list.html     模板库管理页
├── static/
│   ├── css/style.css
│   └── js/main.js
├── .env.example                环境变量模板
├── requirements.txt            flask / openai / python-docx / python-dotenv
└── 项目综述.md                  原始调研与需求分析文档
```

---

## 🚀 快速开始

```bash
git clone https://github.com/JJZ42/briefing-tool.git
cd briefing-tool

# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置密钥
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

# 3. 初始化数据库（建表 + 写入示例模板）
python init_db.py

# 4. 启动
python run.py
# → http://127.0.0.1:5000
```

**生成参数**（`config.py`）：`GENERATION_TEMPERATURE = 0.4`、`GENERATION_MAX_TOKENS = 4096`。
温度取 0.4 是刻意压低的——公文要的是稳定和合规，不是文采。

---

## 🗂️ 数据库设计

**templates 表**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK AUTOINCREMENT | 模板 ID |
| title | TEXT NOT NULL | 模板标题（真实范文标题） |
| category | TEXT NOT NULL, default '通知' | 公文类别 |
| content | TEXT NOT NULL | 模板全文，供 LLM 学习文风 |
| summary | TEXT | 一句话摘要，辅助匹配 |
| created_at | TIMESTAMP | 创建时间 |

**history 表**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK AUTOINCREMENT | 记录 ID |
| topic | TEXT | 用户输入的通知事项 |
| keywords | TEXT | 用户输入的关键词 |
| matched_template_id | INTEGER FK → templates(id) ON DELETE SET NULL | 本次匹配到的模板 |
| result | TEXT NOT NULL | 生成的公文全文 |
| created_at | TIMESTAMP | 生成时间 |

外键开启 `PRAGMA foreign_keys = ON`，模板被删除时历史记录不会连带丢失，只把关联置空。

---

## 📚 内置示例模板

`init_db.py` 写入 3 个示例模板作为冷启动数据，覆盖最常用的三类：

| 类别 | 示例标题 |
|---|---|
| 通知 | 关于做好 2024 年春节期间安全生产工作的通知 |
| 纪要 | 张江集团 2024 年第一季度重点工作推进会会议纪要 |
| 简报 | 张江集团 2024 年 2 月工作简报 |

模板库的设计目标是覆盖 **通知 / 会议纪要 / 情况汇报 / 请示 / 批复 / 函 / 简报 /
领导讲话稿 / 工作总结 / 活动方案** 共 10 类。当前仓库内置 3 类示例，
其余通过模板管理页（`/templates`）或 `POST /api/templates` 自行补充——
**实际使用时，模板应该来自本单位的历史范文，而不是仓库里的示例。**

---

## 🧠 Prompt 设计

`services/ai_writer.py` 中的 System Prompt 定义了 5 条硬约束：

1. **格式规范** — 严格遵循公文格式（标题、称呼、正文、落款、日期），正文层次使用
   「一、」「（一）」「1.」的标准结构
2. **措辞得体** — 正式、严谨、简洁，符合国有企业公文风格，避免口语化和情绪化表达
3. **忠于输入** — 只使用用户提供的关键词和要点，不凭空编造具体数据、人名、日期，
   不确定的内容用「×××」占位
4. **参考模板** — 学习所提供模板的语气、句式、段落结构，确保风格一致
5. **完整输出** — 生成完整全文，不省略任何部分

第 3 条是这个项目里我认为最重要的一条。**公文场景里，模型编一个假的参会人数或
一个不存在的日期，比生成得平淡要严重得多。** 用占位符把「不知道」显式暴露出来，
交给人工填写，比让模型猜要安全。

---

## 📡 API 一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 生成表单首页 |
| GET | `/history` | 历史记录页 |
| GET | `/templates` | 模板库管理页 |
| GET | `/result/<id>` | 单条生成结果页 |
| POST | `/api/generate` | 提交生成请求（keywords / topic） |
| GET | `/api/result/<id>/docx` | 导出 Word 文档 |
| GET | `/api/history` | 历史记录列表 |
| DELETE | `/api/history/<id>` | 删除历史记录 |
| GET | `/api/templates` | 模板列表 |
| GET | `/api/templates/<id>` | 模板详情 |
| POST | `/api/templates` | 新增模板 |
| DELETE | `/api/templates/<id>` | 删除模板 |

---

## ⚠️ 已知问题与改进方向

诚实地列出来，这些是我知道但还没修的：

- **`config.py` 和 `ai_writer.py` 会在启动时把 API Key 的前 12 位和后 4 位打印到 stdout。**
  本地调试方便，但部署到服务器后这些日志会被收集，属于密钥泄露风险。
  改进：只在 `DEBUG` 为真时打印，或改为只输出「已配置 / 未配置」。
- **`run.py` 用 `debug=True` 启动**，生产环境必须换成 gunicorn / waitress。
- **同步阻塞**：LLM 调用是同步的，生成期间请求会挂住。并发场景需要改为异步或任务队列。
- **无鉴权**：任何人都能访问和删除历史记录，只能在内网使用。
- **`.obsidian/` 目录被提交进了仓库**，属于编辑器配置噪音，应加入 `.gitignore`。
- **未做多租户**：模板库是全局的，多个单位共用需要加隔离。

---

## 📄 License

[MIT](LICENSE)

---

<sub>本项目基于真实企业实习调研开发，仓库中的模板内容为示例数据。</sub>
