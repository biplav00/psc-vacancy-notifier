import os

from .discord import DiscordNotifier

# Add a notifier: write a class with `notify(vacancies)`, register a factory here.
NOTIFIERS = {
    "discord": lambda: DiscordNotifier(os.environ["DISCORD_WEBHOOK_URL"]),
}
