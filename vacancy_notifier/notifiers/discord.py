from ..http import post_json
from ..models import Vacancy

BATCH = 10  # Discord's max embeds per message


class DiscordNotifier:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def notify(self, vacancies: list[Vacancy]) -> None:
        if not vacancies:
            post_json(self.webhook_url, {"content": "No new vacancies since the last check."})
            return
        for i in range(0, len(vacancies), BATCH):
            post_json(self.webhook_url, {"embeds": [self.embed(v) for v in vacancies[i : i + BATCH]]})

    @staticmethod
    def embed(v: Vacancy) -> dict:
        return {
            "title": v.title[:256],
            "url": v.url,
            "description": v.organization[:4096],
            "color": 3447003,
            "fields": [{"name": k, "value": (val or "-")[:1024], "inline": True} for k, val in v.details.items()],
            "footer": {"text": v.source.upper()},
        }
