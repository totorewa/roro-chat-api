import logging
import time
from typing import Optional

from db.src import SrcRepository, SrcCategory, SrcRun

class SrcSyncer:
    INTERVAL_IN_SECONDS = 86400  # 24 hours

    def __init__(self, repo: Optional[SrcRepository] = None):
        self.repo = repo or SrcRepository()
        self.ignored_categories = set()

    async def try_sync_all(self):
        for category in SrcCategory:
            await self.try_sync_category(category)

    async def try_sync_category(self, category: SrcCategory):
        if category in self.ignored_categories or not self.ready_to_sync(category):
            return
        logging.info(f"Syncing {category.value} category")
        api = self.get_api(category)
        if not api:
            logging.error(f"No API found for {category.value} category")
            self.ignored_categories.add(category)
            return
        try:
            leaderboard = await api.get_leaderboard()
        except Exception as e:
            logging.error(f"Failed to sync {category.value} category: {e}")
            return

        leaderboard = leaderboard.get('data', {})
        lb_runs = leaderboard.get('runs', [])
        logging.info(f"Found {len(lb_runs)} runs for {category.value} category")
        players = {p['id']: (p.get('names', {}).get('international', None) or 'UNKNOWN') for p in
                   leaderboard.get('players', {}).get('data', []) if 'id' in p and p['id']}
        runs: list[SrcRun] = []
        for lb_run in lb_runs:
            run = lb_run.get('run', {})
            place = lb_run.get('place', 0)
            verified_time = run.get('times', {}).get('primary_t', None)
            if not verified_time:
                continue
            run_players = run.get('players', [])
            if not run_players:
                continue
            user_id = run_players[0].get('id', None)
            if not user_id:
                continue
            name = players.get(user_id, 'UNKNOWN')
            runs.append(self.repo.init_run(category, place, user_id, name, verified_time))
        self.repo.replace_runs(category, runs)
        self.repo.set_last_updated(category, int(time.time()))

    def ready_to_sync(self, category: SrcCategory) -> bool:
        now = time.time()
        last_sync = self.repo.get_last_updated(category)
        return now - last_sync >= self.INTERVAL_IN_SECONDS

    @staticmethod
    def get_api(category: SrcCategory):
        if category == SrcCategory.ANY_PERCENT:
            from leaderboards.src.api import AnyPercentSpeedrunAPI
            return AnyPercentSpeedrunAPI()
        return None
