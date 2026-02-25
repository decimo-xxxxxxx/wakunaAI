from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class Settings:
    discord_token: str
    discord_event_channel_id: int
    db_user: str
    db_password: str
    db_dsn: str
    reconcile_interval_sec: int = 600
    slot_count: int = 3


    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            discord_token=os.environ["DISCORD_TOKEN"],
            discord_event_channel_id=int(os.environ["DISCORD_EVENT_CHANNEL_ID"]),
            db_user=os.environ["DB_USER"],
            db_password=os.environ["DB_PASSWORD"],
            db_dsn=os.environ["DB_DSN"],
            reconcile_interval_sec=int(os.getenv("RECONCILE_INTERVAL_SEC", "600")),
            slot_count=int(os.getenv("DEFAULT_SLOT_COUNT", "3")),
        )
