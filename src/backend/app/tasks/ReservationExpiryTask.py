import asyncio
import logging

from sqlalchemy.exc import SQLAlchemyError

from ..main.Item import Item
from ..main.Log import Log
from ..main.Reservation import Reservation


class ReservationExpiryTask:
    def __init__(self, database, sessions, clock, interval=30):
        self.database, self.sessions, self.clock = database, sessions, clock
        self.interval = interval
        self._task = None
        self._stop = asyncio.Event()

    async def start(self):
        if self._task is None:
            self._stop.clear()
            self._task = asyncio.create_task(self._loop())

    def runOnce(self, session=None):
        if session is None:
            with self.database.transaction(write=True) as owned:
                return self.runOnce(owned)
        now = self.clock.nowMilliseconds()
        rows = self.database.query(
            session,
            Reservation,
            (
                Reservation.status == "待确认",
                Reservation.created_at <= now - Reservation.DAY,
            ),
        )["rows"]
        count = 0
        for row in rows:
            item = self.database.get(session, Item, row.item_id)
            if row.expire(now, item):
                self.database.save(
                    session, Log.createEntry(None, "超时", row.id, row.reason, now)
                )
                count += 1
        self.sessions.removeExpiredSessions(session, now)
        return count

    async def stop(self):
        if self._task is not None:
            self._stop.set()
            await self._task
            self._task = None

    async def _loop(self):
        while not self._stop.is_set():
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=self.interval)
            except TimeoutError:
                try:
                    await asyncio.to_thread(self.runOnce)
                except SQLAlchemyError:
                    logging.getLogger(__name__).exception(
                        "预约超时任务暂时失败，将重试"
                    )
