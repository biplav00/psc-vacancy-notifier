# Vacancy notifier

Once a day at 09:00 Nepal time, GitHub Actions checks for new vacancies (currently PSC Nepal's संगठित संस्था vacancy notices) and posts them to Discord. It uses Python 3 with the standard library only, so there's nothing to install.

## Setup
1. In Discord, open Channel settings → Integrations → Webhooks → New Webhook, then copy its URL.
2. In GitHub, open Repo → Settings → Secrets → Actions and add `DISCORD_WEBHOOK_URL`.
3. In the Actions tab, run "check vacancies" by hand. The first run only records the current vacancies; after that, every check posts the new ones, or "No new vacancies".

## Local
```
python3 -m unittest                  # tests, offline
python3 -m vacancy_notifier --dry-run    # live fetch, prints new vacancies, sends and saves nothing
DISCORD_WEBHOOK_URL=... python3 -m vacancy_notifier
```

## Layout
```
vacancy_notifier/
  app.py          run(): fetch each source → diff against state → notify → save
  models.py       Vacancy (the shape every source returns)
  store.py        SeenStore: state/seen.json, keys like "psc:<notice id>"
  http.py         get_json / post_json (stdlib urllib, retries on 429)
  sources/        one file per site, registered in sources/__init__.py
  notifiers/      one file per channel, registered in notifiers/__init__.py
```

**Adding a site:** create `sources/<site>.py` with a class that has `name` and `fetch() -> list[Vacancy]`, then add it to `SOURCES`. Its first run records its current vacancies without posting them, so there's no flood.
**Adding a channel:** create `notifiers/<channel>.py` with a class that has `notify(vacancies)` (an empty list means nothing new), then add a factory to `NOTIFIERS`.
**Choosing them:** set the env vars `SOURCES=psc,other` and `NOTIFIERS=discord,telegram` (defaults: `psc`, `discord`).

## Daily run

GitHub's own `schedule:` can start runs hours late, so [cron-job.org](https://cron-job.org) starts
`check.yml` at exactly 09:00 Nepal time with `POST https://api.github.com/repos/<owner>/<repo>/actions/workflows/check.yml/dispatches`,
body `{"ref":"main"}`, headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`,
`X-GitHub-Api-Version: 2022-11-28` and `Content-Type: application/json`, time zone Asia/Kathmandu.
The token is a fine-grained one limited to this repo (and meroshare-automated) with **Actions: Read and write** only.
