import re
import unicodedata

_STRIP = re.compile(r"[\s\.,!?~\-_/\\()\[\]{}'\"""''…·:;]+")
# 호환 자모(ㅠ, ㅋ) + 조합용 자모(NFKC 변환 결과)
_JAMO_ONLY = re.compile(r"[\u3131-\u318E\u1100-\u11FF\uA960-\uA97F\uD7B0-\uD7FF]+")


def normalize(text: str) -> str:
    """자모 잡음, 공백, 특수문자를 제거하고 소문자로 통일한다."""
    t = _JAMO_ONLY.sub("", text or "")     # NFKC 전에 자모부터 제거
    t = unicodedata.normalize("NFKC", t).lower()
    t = _JAMO_ONLY.sub("", t)              # 변환 후 남은 자모도 제거
    t = _STRIP.sub("", t)
    return t

