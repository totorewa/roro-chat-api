import logging

from db.src import SrcRepository, SrcCategory, SrcRun
from leaderboards.src.sync import SrcSyncer


class SrcLeaderboardCommandHandler:
    def __init__(self, repo: SrcRepository = None, syncer: SrcSyncer = None):
        if syncer and not repo:
            raise ValueError("Can not instantiate SrcRepository because it is already instantiated in SrcSyncer")
        self._repo = repo or SrcRepository()
        self._syncer = syncer or SrcSyncer(self._repo)

    async def handle(self, channel: str, category: str, args: list[str]) -> str | None:
        category = self._get_category(category)
        if not category:
            raise ValueError(f"Invalid category: {category}")
        search = ' '.join(args) if args else channel
        multi_search = [s.strip() for s in search.split(",")]
        runs = []
        missing = []
        for s in multi_search:
            if s.isdigit():
                run = self._repo.get_by_place(category, int(s))
            else:
                run = self._repo.get_by_name(category, s)
            if run:
                await self._check_pending(category, run)
                runs.append(run)
            else:
                missing.append(s)
        if not runs:
            return f"Sorry, I don't know who {missing[0]} is. smh" if len(
                missing) == 1 else "Sorry, I don't know who those people are. smh"
        missing = ", ".join([f"#{s}" if s.isdigit() else s for s in missing])
        if missing:
            missing = f" | Missing: {missing}"
        text = self._get_display_name(category) + " " + " | ".join(
            [run.as_str(include_pending=True) for run in runs]) + missing
        if len(text) > 400:
            text = self._get_display_name(category) + " " + " | ".join(
            [run.as_str() for run in runs]) + missing
        return text if len(text) <= 400 else "Too many results. smh"

    async def sync(self):
        logging.info("Checking leaderboard sync")
        await self._syncer.try_sync_all()

    async def _check_pending(self, category: SrcCategory, run: SrcRun):
        if not run.checked_for_pending:
            api = self._syncer.get_api(category)
            if not api:
                return
            time = await api.get_pending_time_for_user(run.user_id)
            run.set_pending_time(time)
            run.save()

    @staticmethod
    def _get_category(category: str):
        return SrcCategory.from_value(category.lower())

    @staticmethod
    def _get_display_name(category: SrcCategory):
        if category == SrcCategory.ANY_PERCENT:
            return "Any% RSG"
        return category.value.strip().title()
