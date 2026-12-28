import re
from enum import Enum
from typing import Optional

from tinydb import Query

from db.storage import open_store


def format_time(seconds: float, show_fractions = False) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    millis = f".{millis:03d}" if show_fractions else ""
    formatted = f"{hours}:{minutes:02d}:{secs:02d}" if hours > 0 else f"{minutes}:{secs:02d}"
    return f"{formatted}{millis}"


class SrcCategory(Enum):
    ANY_PERCENT = "any"

    @classmethod
    def from_value(cls, value: str):
        for category in cls:
            if category.value == value:
                return category
        return None


class SrcRun:
    def __init__(self, table, place: int, user_id: str, name: str, verified_time: float):
        self._table = table
        self.place = place
        self.user_id = user_id
        self.name = name
        self.verified_time = verified_time
        self._pending_time = None
        self._checked_for_pending = False

    @property
    def pending_time(self):
        return self._pending_time

    @property
    def checked_for_pending(self):
        return self._checked_for_pending

    def set_pending_time(self, time: Optional[float]):
        self._pending_time = time
        self._checked_for_pending = True

    def as_str(self, include_place=True, include_pending=False):
        place = f"#{self.place}: " if include_place else ""
        place = f"{place}{self.name} ({format_time(self.verified_time, True)})"
        if include_pending and self._pending_time:
            place = f"{place} [pending: {format_time(self._pending_time, True)}]"
        return place

    def as_dict(self):
        return {
            'place': self.place,
            'user_id': self.user_id,
            'name': self.name,
            'verified_time': self.verified_time,
            'pending_time': self._pending_time,
            'checked_for_pending': self._checked_for_pending,
        }

    def save(self):
        self._table.upsert(self.as_dict(), Query().user_id == self.user_id)

    def __str__(self):
        return self.as_str()

    @staticmethod
    def from_dict(table, data: dict):
        run = SrcRun(table, data['place'], data['user_id'], data['name'], data['verified_time'])
        run._pending_time = data.get('pending_time', None)
        run._checked_for_pending = data.get('checked_for_pending', False)
        return run


class SrcRepository:
    def __init__(self, db='data/src.json'):
        self._db = open_store(db)
        self._meta_table = self._db.table('meta')
        self._tables = {src.value: self._db.table(src.value) for src in SrcCategory}

    def get_by_place(self, category: SrcCategory, place: int) -> Optional[SrcRun]:
        table = self._get_cat_table(category)
        results = table.search(Query().place == place)
        return SrcRun.from_dict(table, results[0]) if results else None

    def get_by_name(self, category: SrcCategory, name: str) -> Optional[SrcRun]:
        table = self._get_cat_table(category)
        results = table.search(
            (Query().name.matches(name, flags=re.IGNORECASE)))
        return SrcRun.from_dict(table, results[0]) if results else None

    def get_by_range(self, category: SrcCategory, start: int, end: int) -> list[SrcRun]:
        table = self._get_cat_table(category)
        results = table.search(
            (Query().place >= start) & (Query().place <= end))
        return [SrcRun.from_dict(table, results) for results in results]

    def replace_runs(self, category: SrcCategory, runs: list[SrcRun]):
        table = self._get_cat_table(category)
        table.truncate()
        mapped_runs = [run.as_dict() for run in runs]
        table.insert_multiple(mapped_runs)

    def get_last_updated(self, category: SrcCategory) -> int:
        meta = self._meta_table.search(Query().category == category.value)
        return meta[0].get('last_updated', 0) if meta else 0

    def set_last_updated(self, category: SrcCategory, timestamp: int):
        self._meta_table.upsert({'category': category.value, 'last_updated': timestamp},
                                Query().category == category.value)

    def init_run(self, category: SrcCategory, place: int, user_id: str, name: str, verified_time: float):
        table = self._get_cat_table(category)
        return SrcRun(table, place, user_id, name, verified_time)

    def _get_cat_table(self, category: SrcCategory):
        key = f"{category.value}_runs"
        if category not in self._tables:
            self._tables[key] = self._db.table(category.value)
        return self._tables[key]
