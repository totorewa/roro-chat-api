from typing import Optional

import aiohttp


class SpeedrunAPI:
    BASE_URL = "https://www.speedrun.com/api/v1"
    LEADERBOARD_URL_TEMPLATE = BASE_URL + "/leaderboards/{game}/category/{category}"
    PENDING_RUNS_URL_TEMPLATE = BASE_URL + "/runs?status=new&orderby=submitted&direction=desc&game={game}&user={user}"

    def __init__(self, game_id: str, category_id: str):
        self.game_id = game_id
        self.category_id = category_id

    @property
    def leaderboard_url(self):
        cat_vars = self._get_category_vars()
        query_string = "&".join(f"var-{key}={value}" for key, value in cat_vars.items())
        if query_string:
            query_string = f"&{query_string}"
        return f"{self.LEADERBOARD_URL_TEMPLATE.format(game=self.game_id, category=self.category_id)}?embed=players{query_string}"

    async def get_leaderboard(self) -> dict:
        async with aiohttp.ClientSession() as client:
            async with client.get(self.leaderboard_url) as response:
                response.raise_for_status()
                return await response.json()

    async def get_pending_time_for_user(self, user_id: str) -> Optional[float]:
        url = self.PENDING_RUNS_URL_TEMPLATE.format(game=self.game_id, user=user_id)
        async with aiohttp.ClientSession() as client:
            async with client.get(url) as response:
                response.raise_for_status()
                runs = (await response.json()).get('data', [])
                if not runs:
                    return None
                cat_variables = self._get_category_vars()
                for run in runs:
                    if run.get('category', '') != self.category_id:
                        continue
                    values = run.get('values', {})
                    matched = True
                    for key, value in cat_variables.items():
                        if values.get(key, '') != value:
                            matched = False
                            break
                    if not matched:
                        continue
                    return run.get('times', {}).get('primary_t', None)


    def _get_category_vars(self):
        return {}

class AnyPercentSpeedrunAPI(SpeedrunAPI):
    def __init__(self):
        super().__init__("j1npme6p", "mkeyl926")

    def _get_category_vars(self):
        return {
            "jlzkwql2": "mln68v0q", # Version 1.16.1
            "r8rg67rn": "21d4zvp1", # Random Seed Generation
        }