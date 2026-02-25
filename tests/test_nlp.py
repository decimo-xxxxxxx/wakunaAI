from wakuna_bot.models import Intent
from wakuna_bot.nlp import classify_mention_text, detect_dm_entry_kind


def test_intent_content() -> None:
    res = classify_mention_text("<@123> 今月のイベント内容は？")
    assert res.intent == Intent.THIS_MONTH_CONTENT


def test_intent_slots() -> None:
    res = classify_mention_text("<@123> 今月の候補日程は？")
    assert res.intent == Intent.THIS_MONTH_SLOTS


def test_intent_game_desc_with_keyword() -> None:
    res = classify_mention_text("<@123> どんなゲーム マイクラ")
    assert res.intent == Intent.GAME_DESC
    assert res.keyword == "マイクラ"


def test_dm_kind_date_only() -> None:
    assert detect_dm_entry_kind("2/28の20時でやりたい") == "DATE_ONLY"


def test_dm_kind_new_game() -> None:
    assert detect_dm_entry_kind("https://example.com これやりたい") == "NEW_GAME"
