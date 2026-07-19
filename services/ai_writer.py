"""AI 写作服务 —— DeepSeek API 调用 + docx 导出"""
import os
import re
import tempfile
from openai import OpenAI
from docx import Document
from docx.shared import Pt, Cm

# 确保能从父目录 import config
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    GENERATION_TEMPERATURE,
    GENERATION_MAX_TOKENS,
)

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

# 诊断：打印实际使用的 key
_key_show = DEEPSEEK_API_KEY[:12] + "..." + DEEPSEEK_API_KEY[-4:] if len(DEEPSEEK_API_KEY) > 12 else "(空)"
print(f"🤖 AI Writer 初始化，API Key: {_key_show}, Base URL: {DEEPSEEK_BASE_URL}")

# ── System Prompt ─────────────────────────────────────────

SYSTEM_PROMPT = """你是一位专业的集团办公室公文写作助手。你的任务是根据提供的模板风格和用户需求，生成格式规范、措辞得体的公文初稿。

写作要求：
1. **格式规范**：严格遵循公文格式，包括标题、称呼（如适用）、正文、落款、日期。正文层次使用"一、""（一）""1."的标准结构。
2. **措辞得体**：用语正式、严谨、简洁，符合国有企业公文风格。避免口语化、情绪化表达。
3. **忠于输入**：只使用用户提供的关键词和要点来撰写，不要凭空编造具体数据、人名、日期。不确定的内容用"×××"占位。
4. **参考模板**：仔细学习提供的模板的语气、句式、段落结构，确保生成的文稿与模板风格一致。
5. **完整输出**：生成完整的公文全文，不要省略任何部分。"""


# ── 模板匹配 ──────────────────────────────────────────────

def match_template(topic: str, keywords: str, templates: list[dict]) -> int | None:
    """根据用户输入，从模板库中 AI 自动匹配最相关的模板，返回模板 ID"""
    if not templates:
        return None

    # 构建模板摘要列表
    template_list = []
    for t in templates:
        template_list.append(
            f"ID:{t['id']} | 分类:{t.get('category','')} | 标题:{t['title']} | 摘要:{t.get('summary','')}"
        )
    template_text = "\n".join(template_list)

    match_prompt = f"""以下是模板库中的所有模板：

{template_text}

用户需求：
- 主题：{topic or '未指定'}
- 关键词/要点：{keywords or '未指定'}

请从上述模板中选择最匹配用户需求的一篇模板，只返回模板的 ID 数字。如果没有合适的，返回 0。只返回数字，不要其他内容。"""

    try:
        response = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": "你是一个模板匹配助手。只返回数字ID，不要其他内容。"},
                {"role": "user", "content": match_prompt},
            ],
            temperature=0.1,
            max_tokens=10,
        )
        text = response.choices[0].message.content.strip()
        # 提取数字
        match = re.search(r"\d+", text)
        if match:
            tid = int(match.group())
            if tid > 0:
                return tid
        return None
    except Exception:
        return None


# ── 文章生成 ──────────────────────────────────────────────

def generate_article(
    template_content: str,
    template_title: str,
    topic: str,
    keywords: str,
) -> str:
    """使用模板 + 用户输入生成公文初稿"""

    user_prompt = f"""请参考以下模板的格式和风格，根据用户需求生成一篇新的公文。

【参考模板 — {template_title}】

{template_content}

【用户需求】
- 主题：{topic or '未指定'}
- 关键词/要点：{keywords or '未指定'}

请生成公文全文："""

    response = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=GENERATION_TEMPERATURE,
        max_tokens=GENERATION_MAX_TOKENS,
    )

    return response.choices[0].message.content.strip()


# ── docx 导出 ─────────────────────────────────────────────

def export_docx(text: str, topic: str = "公文") -> str:
    """将生成结果导出为 .docx 文件，返回文件路径"""

    doc = Document()

    # 页面设置
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)

    # 将文本按行写入，保留空行
    lines = text.split("\n")
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            doc.add_paragraph("")  # 空行
            continue

        para = doc.add_paragraph()
        run = para.add_run(stripped)

        # 第一行作为标题
        if i == 0:
            run.bold = True
            run.font.size = Pt(16)
            para.alignment = 1  # 居中
        else:
            run.font.size = Pt(12)

        run.font.name = "SimSun"

    # 保存到临时文件
    fd, filepath = tempfile.mkstemp(suffix=".docx", prefix="briefing_")
    os.close(fd)
    doc.save(filepath)
    return filepath
