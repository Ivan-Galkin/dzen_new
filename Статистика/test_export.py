import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import export_stats as s


class Reports(unittest.TestCase):
    def test_dates(self):
        url = s.report_url("Барская воля", s.START + s.DAY)
        self.assertTrue(url.endswith("intervalStart=1796936400000&intervalEnd=1797022799999"))
        folder = "ЖЖИ"
        today = s.START + 8 * s.DAY
        existing = {(folder, today - n * s.DAY): ("path", "blob") for n in range(1, 9)}
        self.assertEqual(list(s.plan(folder, today, existing)),
                         [today - n * s.DAY for n in range(1, 6)])
        del existing[folder, today - 7 * s.DAY]
        self.assertEqual(list(s.plan(folder, today, existing)),
                         [today - n * s.DAY for n in (1, 2, 3, 4, 5, 7)])
        early = s.START + 2 * s.DAY
        self.assertEqual(list(s.plan(folder, early, {})),
                         [early - n * s.DAY for n in range(1, 6)])

    def test_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            remote = Path(tmp) / "remote"
            cache = Path(tmp) / "cache"
            for repo in [remote, cache]:
                repo.mkdir()
                s.git(repo, "init", "--bare", "-b", "master")
            name = "Аналитика/Выгрузки/Барская воля/dzen_stat_2026-12-10_2026-12-10 (3).xlsx"
            key = ("Барская воля", s.START)
            with patch.object(s, "REMOTE", remote.as_uri()):
                blob = s.git(remote, "hash-object", "-w", "--stdin", data=b"original")
                s.git(remote, "update-index", "--add", "--cacheinfo", "100644", blob, name)
                tree = s.git(remote, "write-tree")
                head = s.git(remote, "-c", "user.name=Test", "-c", "user.email=test@localhost",
                             "commit-tree", tree, "-m", "initial")
                s.git(remote, "update-ref", "refs/heads/master", head)
                self.assertEqual(s.fetch(cache), head)
                files = s.inventory(cache, head)
                self.assertEqual(files[key], (name, blob))
                new = s.git(cache, "hash-object", "-w", "--stdin", data=b"updated")
                result = s.publish(cache, head, files, {key:(name,new)})
                self.assertEqual(s.fetch(cache), result)
                self.assertEqual(s.inventory(cache, result), {key:(name,new)})
                self.assertEqual(s.publish(cache, result, files, {key:(name,new)}),result)

    def test_download_without_summary_or_date_label(self):
        page = MagicMock()
        page.url = s.report_url("Барская воля", s.START)
        reports = MagicMock()
        upper, lower = MagicMock(), MagicMock()
        upper.bounding_box.return_value = {"y": 280}
        lower.bounding_box.return_value = {"y": 640}
        reports.all.return_value = [lower, upper]

        def locate(label, **kwargs):
            if isinstance(label, str):
                self.assertIn(label, ("Все платформы", "По дате события", "Выбранный период"))
                return MagicMock()
            self.assertTrue(label.fullmatch("Отчёт"))
            self.assertTrue(label.fullmatch("Отчет"))
            return MagicMock(filter=MagicMock(return_value=reports))

        page.get_by_text.side_effect = locate
        with patch.object(s, "validate") as check:
            s.download(page, "Барская воля", s.START, Path("report.xlsx"))
            lower.click.assert_called_once()
            upper.click.assert_not_called()
            check.assert_called_once_with(Path("report.xlsx"), "Барская воля", s.START)

    @patch.object(s, "sleep")
    def test_timeout_during_upload(self, sleep):
        key = ("ЖЖИ", s.START)
        batch = {key: ("report.xlsx", "new")}
        with patch.object(s, "inventory", side_effect=[{}, batch]), \
             patch.object(s, "git", side_effect=[None, None, "tree", "old", "commit",
                s.subprocess.TimeoutExpired("push", 240), RuntimeError("network"), None, "updated",
                None, "tree", "tree"]) as git:
            self.assertEqual(s.publish(None, "head", {}, batch, MagicMock()), "updated")
            self.assertEqual(sum(call.args[1] == "push" for call in git.call_args_list), 1)
