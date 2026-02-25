from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime

import oracledb

from wakuna_bot.db.sql import MERGE_DM_STATE_SQL, MERGE_RESPONSE_SQL
from wakuna_bot.dm_flow import DMState
from wakuna_bot.models import EventPhase


@dataclass(slots=True)
class DBConfig:
    user: str
    password: str
    dsn: str


class Repository:
    def __init__(self, cfg: DBConfig) -> None:
        self.pool = oracledb.create_pool(
            user=cfg.user,
            password=cfg.password,
            dsn=cfg.dsn,
            min=1,
            max=3,
            increment=1,
        )

    @contextmanager
    def conn(self):
        connection = self.pool.acquire()
        try:
            yield connection
            connection.commit()
        finally:
            self.pool.release(connection)

    def keep_alive(self) -> int:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM dual")
                row = cursor.fetchone()
                return int(row[0])

    def upsert_response(self, event_id: int, user_id: int, status: str) -> None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute(MERGE_RESPONSE_SQL, event_id=event_id, user_id=str(user_id), status=status)

    def toggle_vote(self, event_id: int, slot_id: int, user_id: int) -> None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT 1 FROM votes WHERE event_id = :1 AND slot_id = :2 AND user_id = :3",
                    [event_id, slot_id, str(user_id)],
                )
                if cursor.fetchone():
                    cursor.execute(
                        "DELETE FROM votes WHERE event_id = :1 AND slot_id = :2 AND user_id = :3",
                        [event_id, slot_id, str(user_id)],
                    )
                else:
                    cursor.execute(
                        "INSERT INTO votes (event_id, slot_id, user_id) VALUES (:1, :2, :3)",
                        [event_id, slot_id, str(user_id)],
                    )

    def save_dm_state(self, state: DMState) -> None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute(MERGE_DM_STATE_SQL, **asdict(state))

    def load_dm_state(self, user_id: int) -> DMState | None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT user_id, kind, step, tmp_category, tmp_party_size,
                           tmp_duration, tmp_link, tmp_game_name
                    FROM dm_states
                    WHERE user_id = :1
                    """,
                    [str(user_id)],
                )
                row = cursor.fetchone()
                if not row:
                    return None
                return DMState(
                    user_id=int(row[0]),
                    kind=row[1],
                    step=int(row[2]),
                    tmp_category=row[3],
                    tmp_party_size=row[4],
                    tmp_duration=row[5],
                    tmp_link=row[6],
                    tmp_game_name=row[7],
                )

    def delete_dm_state(self, user_id: int) -> None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM dm_states WHERE user_id = :1", [str(user_id)])

    def ensure_monthly_event(self, year_month: str, phase: EventPhase, game_id: int, channel_id: int, start_day: int, end_day: int, deadline_at: datetime) -> int | None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT id FROM events WHERE year_month = :1 AND phase = :2", [year_month, phase.value])
                if cursor.fetchone():
                    return None
                out_id = cursor.var(oracledb.NUMBER)
                cursor.execute(
                    """
                    INSERT INTO events (year_month, phase, mode, game_id, channel_id, window_start_day, window_end_day, deadline_at)
                    VALUES (:1, :2, 'MONTHLY', :3, :4, :5, :6, :7)
                    RETURNING id INTO :8
                    """,
                    [year_month, phase.value, game_id, str(channel_id), start_day, end_day, deadline_at, out_id],
                )
                return int(out_id.getvalue()[0])

    def create_slots(self, event_id: int, starts_at_list: list[datetime]) -> None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                for i, starts_at in enumerate(starts_at_list, start=1):
                    cursor.execute(
                        "INSERT INTO event_slots (event_id, slot_index, starts_at) VALUES (:1, :2, :3)",
                        [event_id, i, starts_at],
                    )

    def find_h1_activity(self, year_month: str) -> tuple[int, int] | None:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT id FROM events WHERE year_month = :1 AND phase = 'H1'", [year_month])
                row = cursor.fetchone()
                if not row:
                    return None
                event_id = int(row[0])
                cursor.execute("SELECT COUNT(*) FROM responses WHERE event_id = :1", [event_id])
                responses = int(cursor.fetchone()[0])
                cursor.execute("SELECT COUNT(*) FROM votes WHERE event_id = :1", [event_id])
                votes = int(cursor.fetchone()[0])
                return responses, votes

    def choose_game_id(self) -> int:
        with self.conn() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id FROM (
                      SELECT g.id,
                             (10 + NVL(req.cnt, 0) - CASE
                               WHEN g.last_played_at >= SYSTIMESTAMP - INTERVAL '60' DAY THEN 2
                               ELSE 0
                             END) score
                      FROM games g
                      LEFT JOIN (
                        SELECT game_id, COUNT(*) cnt FROM game_requests GROUP BY game_id
                      ) req ON req.game_id = g.id
                      ORDER BY score DESC, g.created_at ASC
                    )
                    WHERE ROWNUM = 1
                    """
                )
                row = cursor.fetchone()
                if row:
                    return int(row[0])
                out_id = cursor.var(oracledb.NUMBER)
                cursor.execute(
                    "INSERT INTO games (game_key, name, category, description, is_core) VALUES ('core_misc', 'おすすめゲーム', 'OTHER', '初期ゲーム', 'Y') RETURNING id INTO :1",
                    [out_id],
                )
                return int(out_id.getvalue()[0])
