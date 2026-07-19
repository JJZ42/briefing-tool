"""SQLite 数据库操作 —— 模板表 + 历史记录表"""
import sqlite3
from datetime import datetime
from config import DATABASE_PATH


def get_db() -> sqlite3.Connection:
    """获取数据库连接"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """初始化数据库：建表"""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS templates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            category    TEXT    NOT NULL DEFAULT '通知',
            content     TEXT    NOT NULL,
            summary     TEXT    NOT NULL DEFAULT '',
            created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS history (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            topic                 TEXT    NOT NULL DEFAULT '',
            keywords              TEXT    NOT NULL DEFAULT '',
            matched_template_id   INTEGER,
            result                TEXT    NOT NULL,
            created_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (matched_template_id) REFERENCES templates(id) ON DELETE SET NULL
        );
    """)
    conn.commit()
    conn.close()


# ── 模板 CRUD ──────────────────────────────────────────────

def add_template(title: str, category: str, content: str, summary: str = "") -> int:
    """新增模板，返回 id"""
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO templates (title, category, content, summary) VALUES (?, ?, ?, ?)",
        (title, category, content, summary),
    )
    conn.commit()
    tid = cur.lastrowid
    conn.close()
    return tid


def get_all_templates() -> list[dict]:
    """获取所有模板（不含正文，用于列表展示）"""
    conn = get_db()
    rows = conn.execute(
        "SELECT id, title, category, summary, created_at FROM templates ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_template(template_id: int) -> dict | None:
    """获取单个模板全文"""
    conn = get_db()
    row = conn.execute("SELECT * FROM templates WHERE id = ?", (template_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_template(template_id: int):
    """删除模板"""
    conn = get_db()
    conn.execute("DELETE FROM templates WHERE id = ?", (template_id,))
    conn.commit()
    conn.close()


# ── 历史记录 CRUD ──────────────────────────────────────────

def add_history(topic: str, keywords: str, matched_template_id: int | None, result: str) -> int:
    """保存生成记录，返回 id"""
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO history (topic, keywords, matched_template_id, result) VALUES (?, ?, ?, ?)",
        (topic, keywords, matched_template_id, result),
    )
    conn.commit()
    hid = cur.lastrowid
    conn.close()
    return hid


def get_all_history() -> list[dict]:
    """获取所有历史记录列表（不含正文）"""
    conn = get_db()
    rows = conn.execute(
        """
        SELECT h.id, h.topic, h.keywords, h.created_at,
               t.title AS template_title
        FROM history h
        LEFT JOIN templates t ON h.matched_template_id = t.id
        ORDER BY h.created_at DESC
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_history(history_id: int) -> dict | None:
    """获取单条历史记录全文"""
    conn = get_db()
    row = conn.execute(
        """
        SELECT h.*, t.title AS template_title
        FROM history h
        LEFT JOIN templates t ON h.matched_template_id = t.id
        WHERE h.id = ?
        """,
        (history_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_history(history_id: int):
    """删除历史记录"""
    conn = get_db()
    conn.execute("DELETE FROM history WHERE id = ?", (history_id,))
    conn.commit()
    conn.close()
