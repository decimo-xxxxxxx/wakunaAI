from __future__ import annotations

from dataclasses import dataclass

CATEGORIES = ("BROWSER", "DISCORD", "SWITCH", "MOBILE", "PC", "OTHER")


@dataclass(slots=True)
class DMState:
    user_id: int
    kind: str
    step: int
    tmp_category: str | None = None
    tmp_party_size: str | None = None
    tmp_duration: str | None = None
    tmp_link: str | None = None
    tmp_game_name: str | None = None


@dataclass(slots=True)
class DMProgress:
    state: DMState
    prompt: str
    completed: bool = False


def new_game_prompts(step: int) -> str:
    prompts = {
        1: "カテゴリを選んでください: BROWSER / DISCORD / SWITCH / MOBILE / PC / OTHER",
        2: "目安人数を教えてください（例: 2-4 / 5-8 / 9+）",
        3: "目安時間を教えてください（例: ~30 / ~60 / 90+）",
        4: "任意リンクを送ってください（なければ 'なし'）",
        5: "最後にゲーム名を教えてください",
    }
    return prompts.get(step, "登録処理を進めます")


def advance_new_game_state(state: DMState, user_input: str) -> DMState:
    if state.step == 1:
        normalized = user_input.strip().upper()
        if normalized not in CATEGORIES:
            raise ValueError("invalid category")
        state.tmp_category = normalized
    elif state.step == 2:
        state.tmp_party_size = user_input.strip()
    elif state.step == 3:
        state.tmp_duration = user_input.strip()
    elif state.step == 4:
        state.tmp_link = None if user_input.strip() == "なし" else user_input.strip()
    elif state.step == 5:
        state.tmp_game_name = user_input.strip()
    state.step += 1
    return state


def process_new_game_message(state: DMState | None, user_id: int, content: str) -> DMProgress:
    if state is None:
        fresh = DMState(user_id=user_id, kind="NEW_GAME", step=1)
        return DMProgress(state=fresh, prompt=new_game_prompts(1))

    advanced = advance_new_game_state(state, content)
    if advanced.step > 5:
        return DMProgress(state=advanced, prompt="新規ゲームを登録しました。ありがとう！", completed=True)
    return DMProgress(state=advanced, prompt=new_game_prompts(advanced.step))
