"""Flask 应用入口"""
from flask import Flask, render_template, request, jsonify, send_file
from config import SECRET_KEY
from models import (
    init_db,
    get_all_templates,
    get_template,
    add_template,
    delete_template,
    add_history,
    get_all_history,
    get_history,
    delete_history,
)
from services.ai_writer import match_template, generate_article, export_docx

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ── 页面路由 ──────────────────────────────────────────────

@app.route("/")
def index():
    """首页 — 生成表单"""
    return render_template("index.html")


@app.route("/history")
def history_page():
    """历史记录页"""
    return render_template("history.html")


@app.route("/templates")
def templates_page():
    """模板管理页"""
    return render_template("templates_list.html")


# ── 生成 API ──────────────────────────────────────────────

@app.route("/api/generate", methods=["POST"])
def api_generate():
    """提交生成请求"""
    data = request.get_json() or {}
    keywords = data.get("keywords", "").strip()
    topic = data.get("topic", "").strip()

    if not keywords and not topic:
        return jsonify({"error": "请输入关键词或通知事项"}), 400

    # Step 1: AI 自动匹配模板
    templates = get_all_templates()
    if not templates:
        return jsonify({"error": "模板库为空，请先添加模板"}), 400

    matched_id = None
    matched_title = None
    matched_content = None

    try:
        matched_id = match_template(topic, keywords, templates)
    except Exception:
        matched_id = None

    if matched_id:
        tmpl = get_template(matched_id)
        if tmpl:
            matched_title = tmpl["title"]
            matched_content = tmpl["content"]

    # 匹配失败或无结果时，使用第一篇模板兜底
    if not matched_content and templates:
        tmpl = get_template(templates[0]["id"])
        if tmpl:
            matched_id = tmpl["id"]
            matched_title = tmpl["title"]
            matched_content = tmpl["content"]

    if not matched_content:
        return jsonify({"error": "无法匹配到合适的模板"}), 400

    # Step 2: AI 生成文章
    try:
        result = generate_article(
            template_content=matched_content,
            template_title=matched_title,
            topic=topic,
            keywords=keywords,
        )
    except Exception as e:
        msg = str(e)
        if "401" in msg or "AuthenticationError" in msg or "authentication" in msg.lower():
            return jsonify({"error": "DeepSeek API Key 无效，请检查 .env 文件中的 DEEPSEEK_API_KEY"}), 500
        return jsonify({"error": f"AI 生成失败：{msg}"}), 500

    # Step 3: 保存历史记录
    history_id = add_history(
        topic=topic or keywords,
        keywords=keywords,
        matched_template_id=matched_id,
        result=result,
    )

    return jsonify({
        "id": history_id,
        "result": result,
        "matched_template": matched_title,
    })


# ── 结果 / docx 导出 ──────────────────────────────────────

@app.route("/result/<int:history_id>")
def result_page(history_id: int):
    """查看历史生成结果"""
    record = get_history(history_id)
    if not record:
        return "记录不存在", 404
    return render_template("result.html", record=record)


@app.route("/api/result/<int:history_id>/docx")
def api_download_docx(history_id: int):
    """下载 .docx"""
    record = get_history(history_id)
    if not record:
        return "记录不存在", 404

    filepath = export_docx(record["result"], record["topic"])
    return send_file(filepath, as_attachment=True, download_name=f"{record['topic']}.docx")


# ── 历史记录 API ──────────────────────────────────────────

@app.route("/api/history")
def api_history():
    """历史记录列表"""
    records = get_all_history()
    return jsonify(records)


@app.route("/api/history/<int:history_id>", methods=["DELETE"])
def api_delete_history(history_id: int):
    """删除历史记录"""
    delete_history(history_id)
    return jsonify({"ok": True})


# ── 模板 CRUD API ─────────────────────────────────────────

@app.route("/api/templates")
def api_templates():
    """模板列表"""
    templates = get_all_templates()
    return jsonify(templates)


@app.route("/api/templates/<int:template_id>")
def api_template_detail(template_id: int):
    """模板详情"""
    tmpl = get_template(template_id)
    if not tmpl:
        return jsonify({"error": "模板不存在"}), 404
    return jsonify(tmpl)


@app.route("/api/templates", methods=["POST"])
def api_add_template():
    """新增模板"""
    data = request.get_json() or {}
    title = data.get("title", "").strip()
    category = data.get("category", "通知").strip()
    content = data.get("content", "").strip()
    summary = data.get("summary", "").strip()

    if not title or not content:
        return jsonify({"error": "标题和内容不能为空"}), 400

    tid = add_template(title, category, content, summary)
    return jsonify({"id": tid, "ok": True})


@app.route("/api/templates/<int:template_id>", methods=["DELETE"])
def api_delete_template(template_id: int):
    """删除模板"""
    delete_template(template_id)
    return jsonify({"ok": True})


# ── 启动 ──────────────────────────────────────────────────

if __name__ == "__main__":
    from config import DEEPSEEK_API_KEY
    key_preview = DEEPSEEK_API_KEY[:10] + "..." + DEEPSEEK_API_KEY[-4:] if len(DEEPSEEK_API_KEY) > 10 else "(未设置)"
    print(f"🔑 DeepSeek API Key: {key_preview}")
    if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY == "sk-your-api-key-here":
        print("⚠️  警告：API Key 未配置或仍为默认值，请编辑 .env 文件！")
    init_db()
    app.run(debug=True, port=5000)
