from ..http import get_json
from ..models import Vacancy

# Public JSON behind https://psc.gov.np/category/sangathit-vacancies (newest first, 10 per page).
# Not the /branch-details/advertisement endpoint: with an empty branch_id it returns one
# random office per call (server-side cache bug), so it silently misses vacancies.
API = "https://psc.gov.np/front/category/sangathit-vacancies?page={page}&search=&from_date=&to_date=&fiscal_year_id="
LISTING = "https://psc.gov.np/category/sangathit-vacancies"
PAGES = 2  # shortcut: newest 20 items; raise if PSC ever posts >20 between runs.


class PSCSource:
    """Public Service Commission, Nepal: संगठित संस्था vacancy notices."""

    name = "psc"

    def __init__(self, url: str = API, pages: int = PAGES):
        self.url, self.pages = url, pages

    def fetch(self) -> list[Vacancy]:
        items = []
        for page in range(1, self.pages + 1):
            try:
                items += self.parse(get_json(self.url.format(page=page)))
            except (KeyError, TypeError) as e:
                raise ValueError(f"PSC API changed shape: {e!r}") from e
        if not items:
            raise ValueError("PSC API returned no vacancies")
        return items

    def parse(self, payload) -> list[Vacancy]:
        rows = payload["data"]["children"]["data"]
        if not isinstance(rows, list):
            raise ValueError("PSC API: 'data.children.data' is not a list")
        out = []
        for r in rows:
            pdf = next((f["location"] for f in r.get("files") or [] if f.get("location")), None)
            out.append(
                Vacancy(
                    source=self.name,
                    id=str(r["id"]),
                    title=r.get("title_np") or r.get("title") or "(untitled)",
                    organization="लोक सेवा आयोग · संगठित संस्था",
                    url=pdf or LISTING,
                    details={
                        "Published": f"{r.get('upload_date_bs') or '-'} ({r.get('upload_date') or '-'})",
                        "Notice PDF": pdf or "-",
                    },
                )
            )
        return out
