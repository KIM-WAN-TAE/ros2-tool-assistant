"""Shared command vocabulary and validation, independent of ROS and the model."""

import math
import re

ALLOWED_MODES = {
    "START",
    "DELIVER",
    "RETURN",
    "FINISH",
    "INFO",
    "LIGHT_ON",
    "LIGHT_OFF",
}
NIPPER_SYNS = [
    "니퍼",
    "니뻐",
    "니빠",
    "롱노즈",
    "롱노즈 플라이어",
    "롱노우즈 플라이어",
    "롱 플라이어",
    "롱플라이어",
    "needle nose",
    "needle-nose",
    "long nose",
    "long-nose",
    "nipper",
]
TOOL_EN_MAP = {
    # 니퍼 계열 전부 nipper로
    **{k: "nipper" for k in NIPPER_SYNS},
    # 그 외
    "커터": "wire_cutter",
    "와이어 스트리퍼": "wire_stripper",
    "M3 나사": "M3",
    "스탠드": "lamp",
    # 영문 그대로 허용
    "wire_cutter": "wire_cutter",
    "wire_stripper": "wire_stripper",
    "M3": "M3",
    "lamp": "lamp",
    "NONE": "NONE",
}

TOOL_KR_MAP = {
    "nipper": "니퍼",
    "wire_cutter": "커터",
    "wire_stripper": "와이어 스트리퍼",
    "M3": "M3 나사",
    "lamp": "스탠드",
    "NONE": "",
}


def _tool_kr_for_speech(tool_en: str) -> str:
    kr = TOOL_KR_MAP.get(tool_en, tool_en or "")
    if kr.upper().startswith("M3"):
        return "엠쓰리 나사"
    return kr


# 받침 판단 → 을/를
def _has_batchim(k: str) -> bool:
    if not k or not k.strip():
        return False
    ch = k.strip()[-1]
    code = ord(ch) - 0xAC00
    if code < 0 or code > 11171:
        return False
    return (code % 28) != 0


def _eulreul(word: str) -> str:
    return "을" if _has_batchim(word) else "를"


_NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
_LENGTH = re.compile(
    rf"({_NUMBER})(?:[~-]({_NUMBER}))?(?:cm|센치|센티|센티미터|센치미터)?"
)


def parse_length_cm(text):
    """Only a complete length or range can publish to the measurement topic."""
    value = re.sub(r"\s*([점.~\-])\s*", r"\1", str(text).strip().lower()).replace(
        "점", "."
    )
    value = re.sub(r"\s+(?=cm|센)", "", value)
    match = _LENGTH.fullmatch(value)
    if not match:
        return None
    numbers = [float(part.replace(",", "")) for part in match.groups() if part]
    if any(not math.isfinite(v) or v > 3.4028234e38 for v in numbers):
        return None
    return sum(numbers) / len(numbers)


def command_payload(parsed):
    """Validate the three fields returned by ToolChatEngine before publishing."""
    mode = parsed.get("mode")
    tool = TOOL_EN_MAP.get(parsed.get("tool_final", "NONE"))
    if (
        mode not in ALLOWED_MODES
        or tool is None
        or (mode == "DELIVER" and tool == "NONE")
    ):
        return None
    section = parsed.get("section", 0)
    if type(section) is not int or not 0 <= section <= 6:
        return None
    return {
        "mode": mode,
        "tool": tool if mode in {"DELIVER", "RETURN", "INFO"} else "NONE",
        "section": section or 1 if mode == "LIGHT_ON" else 0,
    }
