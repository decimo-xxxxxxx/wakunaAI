from wakuna_bot.dm_flow import DMState, process_new_game_message


def test_new_game_flow_start_prompt() -> None:
    progress = process_new_game_message(None, 1, "新しいゲーム")
    assert progress.state.step == 1
    assert "カテゴリ" in progress.prompt


def test_new_game_flow_complete() -> None:
    state = DMState(user_id=1, kind="NEW_GAME", step=1)
    for msg in ["PC", "2-4", "~60", "なし", "ゲームA"]:
        progress = process_new_game_message(state, 1, msg)
        state = progress.state
    assert progress.completed is True
