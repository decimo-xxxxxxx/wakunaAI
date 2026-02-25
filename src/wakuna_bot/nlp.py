from __future__ import annotations

import re
from dataclasses import dataclass

from wakuna_bot.models import Intent

_DATE_PATTERN = re.compile(r"\d{1,2}[/-]\d{1,2}|\d{1,2}日")
_URL_PATTERN = re.compile(r"https?://\S+")


@dataclass(slots=True)
class ParseResult:
    intent: Intent
    keyword: str | None = None


def strip_leading_mention(content: str) -> str:
    return re.sub(r"^<@!?\d+>\s*", "", content).strip()


def classify_mention_text(content: str) -> ParseResult:
    text = strip_leading_mention(content).lower()

    if not text:
        return ParseResult(intent=Intent.HELP)
    if any(token in text for token in ("help", "ヘルプ", "使い方")):
        return ParseResult(intent=Intent.HELP)
    if any(token in text for token in ("候補", "日程", "スロット")):
        return ParseResult(intent=Intent.THIS_MONTH_SLOTS)
    if any(token in text for token in ("参加", "誰", "人数")):
        return ParseResult(intent=Intent.THIS_MONTH_PARTICIPANTS)
    if any(token in text for token in ("どんなゲーム", "概要", "説明")):
        match = re.search(r"(?:どんなゲーム|概要|説明)\s*[?:：]?\s*(.+)$", text)
        return ParseResult(intent=Intent.GAME_DESC, keyword=match.group(1).strip() if match else None)
    if any(token in text for token in ("今月", "なにする", "内容", "イベント")):
        return ParseResult(intent=Intent.THIS_MONTH_CONTENT)
    return ParseResult(intent=Intent.UNKNOWN)


def detect_dm_entry_kind(content: str) -> str:
    has_date = bool(_DATE_PATTERN.search(content))
    has_url = bool(_URL_PATTERN.search(content))
    if has_date and not has_url:
        return "DATE_ONLY"
    return "NEW_GAME"
