"""应用配置"""
import os
from dotenv import load_dotenv, find_dotenv

# 显式指定 .env 路径，避免工作目录不同导致读不到
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(_env_path, override=True)

# DeepSeek API
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 数据库
DATABASE_PATH = os.path.join(os.path.dirname(__file__), "data", "briefing.db")

# 生成参数
GENERATION_TEMPERATURE = 0.4
GENERATION_MAX_TOKENS = 4096

# Flask
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")

# 启动诊断
_key_preview = DEEPSEEK_API_KEY[:12] + "..." + DEEPSEEK_API_KEY[-4:] if len(DEEPSEEK_API_KEY) > 12 else "(未设置)"
print(f"📁 .env 路径: {_env_path}")
print(f"🔑 读取到 API Key: {_key_preview}")
if not DEEPSEEK_API_KEY or "your-api-key" in DEEPSEEK_API_KEY:
    print("⚠️  警告：API Key 未配置或仍为默认值！")
