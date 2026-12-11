import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import export_stats as s


class Reports(unittest.TestCase):
    def test_dates(self):
        url = s.report_url("Барская воля", s.START + s.DAY)
        self.assertTrue(url.endswith("intervalStart=1796936400000&intervalEnd=1797022799999"))
        folder = "ЖЖИ"
        existing = {(folder, s.START): ("path", "blob")}
        self.assertEqual(list(s.plan(folder, s.START + 4*s.DAY, existing)),
                         [s.START + n*s.DAY for n in (3, 2, 1)])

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
