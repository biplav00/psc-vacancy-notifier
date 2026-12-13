import tempfile
import unittest
from pathlib import Path
from unittest import mock

from vacancy_notifier.app import run
from vacancy_notifier.models import Vacancy
from vacancy_notifier.notifiers.discord import DiscordNotifier
from vacancy_notifier.sources.psc import PSCSource
from vacancy_notifier.store import SeenStore


def vac(i, source="fake"):
    return Vacancy(source=source, id=str(i), title=f"Post {i}", organization="Org", url="http://x")


class FakeSource:
    def __init__(self, name, items):
        self.name, self.items = name, items

    def fetch(self):
        return list(self.items)


class FakeNotifier:
    def __init__(self, fail=False):
        self.calls, self.fail = [], fail

    def notify(self, vacancies):
        if self.fail:
            raise RuntimeError("boom")
        self.calls.append(vacancies)


class RunTest(unittest.TestCase):
    def setUp(self):
        self.store = SeenStore(Path(tempfile.mkdtemp()) / "seen.json")
        self.log = lambda _: None

    def go(self, sources, notifiers, **kw):
        return run(sources, notifiers, self.store, log=self.log, **kw)

    def test_first_run_seeds_without_notifying(self):
        n = FakeNotifier()
        self.go([FakeSource("fake", [vac(1), vac(2)])], [n])
        self.assertEqual(n.calls, [])
        self.assertEqual(len(self.store.load()), 2)

    def test_no_new_sends_empty_notification(self):
        src, n = FakeSource("fake", [vac(1)]), FakeNotifier()
        self.go([src], [n])
        self.go([src], [n])
        self.assertEqual(n.calls, [[]])

    def test_new_vacancies_notified_and_saved(self):
        src, n = FakeSource("fake", [vac(1)]), FakeNotifier()
        self.go([src], [n])
        src.items = [vac(3), vac(2), vac(1)]
        new = self.go([src], [n])
        self.assertEqual([v.id for v in new], ["3", "2"])
        self.assertEqual([v.id for v in n.calls[0]], ["3", "2"])
        self.go([src], [n])
        self.assertEqual(n.calls[-1], [])

    def test_failed_notify_keeps_state_for_retry(self):
        src = FakeSource("fake", [vac(1)])
        self.go([src], [FakeNotifier()])
        src.items = [vac(2), vac(1)]
        with self.assertRaises(RuntimeError):
            self.go([src], [FakeNotifier(fail=True)])
        n = FakeNotifier()
        self.go([src], [n])
        self.assertEqual([v.id for v in n.calls[0]], ["2"])

    def test_dry_run_writes_nothing(self):
        self.go([FakeSource("fake", [vac(1)])], [], dry_run=True)
        self.assertFalse(self.store.path.exists())

    def test_new_source_seeds_without_flooding(self):
        a, n = FakeSource("a", [vac(1, "a")]), FakeNotifier()
        self.go([a], [n])
        b = FakeSource("b", [vac(1, "b"), vac(2, "b")])
        self.go([a, b], [n])
        self.assertEqual(n.calls, [])  # b seeded quietly, a had nothing new
        b.items.append(vac(3, "b"))
        self.go([a, b], [n])
        self.assertEqual([v.key for v in n.calls[0]], ["b:3"])


class PSCTest(unittest.TestCase):
    ROW = {"id": 8988, "title_np": "NRB vacancy", "upload_date": "2026-11-19", "upload_date_bs": "2083-08-03",
           "files": [{"location": "https://psc.gov.np/x.pdf"}]}

    def page(self, rows):
        return {"data": {"children": {"data": rows}}}

    def test_parses_and_reads_all_pages(self):
        with mock.patch("vacancy_notifier.sources.psc.get_json",
                        side_effect=[self.page([self.ROW]), self.page([{**self.ROW, "id": 1, "files": []}])]) as g:
            a, b = PSCSource().fetch()
        self.assertEqual(g.call_count, 2)
        self.assertIn("page=2", g.call_args.args[0])
        self.assertEqual((a.key, a.title, a.url), ("psc:8988", "NRB vacancy", "https://psc.gov.np/x.pdf"))
        self.assertEqual(b.url, "https://psc.gov.np/category/sangathit-vacancies")  # no PDF → listing page

    def test_changed_shape_fails_loudly(self):
        for bad in [{"data": {"error": "x"}}, self.page({}), None, self.page([])]:
            with mock.patch("vacancy_notifier.sources.psc.get_json", return_value=bad):
                with self.assertRaises(ValueError):
                    PSCSource().fetch()


class DiscordTest(unittest.TestCase):
    def test_batches_ten_per_message(self):
        with mock.patch("vacancy_notifier.notifiers.discord.post_json") as post:
            DiscordNotifier("u").notify([vac(i) for i in range(25)])
        self.assertEqual([len(c.args[1]["embeds"]) for c in post.call_args_list], [10, 10, 5])

    def test_empty_sends_text(self):
        with mock.patch("vacancy_notifier.notifiers.discord.post_json") as post:
            DiscordNotifier("u").notify([])
        self.assertIn("No new", post.call_args.args[1]["content"])


if __name__ == "__main__":
    unittest.main()
