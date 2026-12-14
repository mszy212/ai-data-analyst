"""配置：API key、模型、路径。key 不硬编码，从用户已有文件读取。"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "retail.db"
OUT_DIR = ROOT / "output"

# 用户的 key 源文件（GitHub 作品里不含此文件，README 说明如何自备）
KEY_FILE = Path(os.environ.get(
    "AI_ANALYST_KEY_FILE",
    r"C:\Users\叶椿阳\Desktop\API-KEY\gpt-dsh.txt",
))

BASE_URL = os.environ.get("AI_ANALYST_BASE_URL", "https://apipaths.com/v1")
MODEL = os.environ.get("AI_ANALYST_MODEL", "gpt-6.2-astra")


def load_key(line_no: int = 9) -> str:
    """按行号读 key（第 9 行是 gpt 最快最稳的 key）。

    key 文件每行格式是 `sk-xxxx 中文备注`，中文备注不能进 HTTP header，
    所以只取行内第一个 sk- 开头的 token。读不到返回空串。
    """
    try:
        lines = KEY_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()
        if line_no <= len(lines):
            for token in lines[line_no - 1].split():
                if token.startswith("sk-"):
                    return token
    except OSError:
        pass
    return ""
