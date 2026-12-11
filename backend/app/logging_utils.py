import logging
import os
import re
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

# backend/app/logging_utils.py -> parents[2] = 레포 루트
LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
RETENTION_DAYS = int(os.getenv("LOG_RETENTION_DAYS", "30"))
# 입력 원문은 기본적으로 남기지 않는다. 개발 중에만 LOG_TEXT=1로 켠다.
LOG_TEXT = os.getenv("LOG_TEXT", "0") == "1"

_PATTERNS = [
    (re.compile(r"\d{6}[-\s]?[1-4]\d{6}"), "[주민번호]"),
    (re.compile(r"0\d{1,2}[-\s.]?\d{3,4}[-\s.]?\d{4}"), "[전화]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[이메일]"),
    (re.compile(r"\d{7,10}"), "[번호]"),
]


def mask(text: str) -> str:
    for pat, repl in _PATTERNS:
        text = pat.sub(repl, text or "")
    return text


def get_logger() -> logging.Logger:
    logger = logging.getLogger("coach")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    LOG_DIR.mkdir(exist_ok=True)
    handler = TimedRotatingFileHandler(
        LOG_DIR / "coach.log", when="midnight",
        backupCount=RETENTION_DAYS, encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def log_event(endpoint: str, status: str, reasons: list[str],
              latency_ms: float, text: str = "") -> None:
    parts = [f"endpoint={endpoint}", f"status={status}",
             f"reasons={','.join(reasons)}", f"latency_ms={latency_ms:.0f}",
             f"text_len={len(text)}"]
    if LOG_TEXT:
        parts.append(f"text={mask(text)[:200]!r}")
    get_logger().info(" ".join(parts))
