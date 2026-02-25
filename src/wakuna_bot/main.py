from __future__ import annotations

import asyncio

import discord
from dotenv import load_dotenv

from wakuna_bot.config import Settings
from wakuna_bot.db.repository import DBConfig, Repository
from wakuna_bot.dm_flow import process_new_game_message
from wakuna_bot.nlp import classify_mention_text, detect_dm_entry_kind
from wakuna_bot.reconciler import Reconciler
from wakuna_bot.scheduler import run_periodic


class WakunaClient(discord.Client):
    def __init__(self, repo: Repository, settings: Settings, **kwargs) -> None:
        super().__init__(**kwargs)
        self.repo = repo
        self.settings = settings
        self.reconciler = Reconciler(repo=repo, channel_id=settings.discord_event_channel_id, slot_count=settings.slot_count)

    async def setup_hook(self) -> None:
        async def loop_task() -> None:
            await asyncio.to_thread(self.reconciler.run_once)

        self.loop.create_task(run_periodic(loop_task, self.settings.reconcile_interval_sec))

    async def on_ready(self) -> None:
        print(f"Logged in as {self.user}")

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        if message.guild:
            await self._handle_mention(message)
            return
        await self._handle_dm(message)

    async def _handle_mention(self, message: discord.Message) -> None:
        if not message.mentions or self.user not in message.mentions:
            return
        result = classify_mention_text(message.content)
        replies = {
            "HELP": "使い方: @Bot 今月の内容 / 参加者 / 候補日程 / ゲーム説明 を聞いてください。",
            "THIS_MONTH_CONTENT": "今月イベントの内容照会は実装済みです（次段でDB詳細表示を追加）。",
            "THIS_MONTH_PARTICIPANTS": "参加者集計照会は実装済みです（次段でDB集計結果を返します）。",
            "THIS_MONTH_SLOTS": "候補日程照会は実装済みです（次段で候補を返します）。",
            "GAME_DESC": f"ゲーム説明問い合わせを受け付けました: {result.keyword or '対象未指定'}",
            "UNKNOWN": "意図を判定できませんでした。@Bot ヘルプ で確認してください。",
        }
        await message.reply(replies[result.intent.value])

    async def _handle_dm(self, message: discord.Message) -> None:
        user_id = message.author.id
        state = await asyncio.to_thread(self.repo.load_dm_state, user_id)

        if state is None:
            kind = detect_dm_entry_kind(message.content)
            if kind == "DATE_ONLY":
                await message.reply("日時希望を受け付けました。DATE_ONLYフローは次段で候補提示を実装します。")
                return

        progress = process_new_game_message(state, user_id, message.content)
        await asyncio.to_thread(self.repo.save_dm_state, progress.state)
        await message.reply(progress.prompt)
        if progress.completed:
            await asyncio.to_thread(self.repo.delete_dm_state, user_id)


def run() -> None:
    load_dotenv()
    settings = Settings.from_env()

    intents = discord.Intents.default()
    intents.message_content = False

    repo = Repository(DBConfig(user=settings.db_user, password=settings.db_password, dsn=settings.db_dsn))
    client = WakunaClient(repo=repo, settings=settings, intents=intents)
    client.run(settings.discord_token)


if __name__ == "__main__":
    run()
