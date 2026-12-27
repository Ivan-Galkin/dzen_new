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
            if label == "Только подписчики":
                button = MagicMock()
                button.count.return_value = 1
                button.evaluate.return_value = False
                return MagicMock(filter=MagicMock(return_value=button))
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

    def test_filter(self):
        folder="Барская воля"
        ordinary=s.report_url(folder,s.START)
        filtered=s.report_url(folder,s.START,True)
        self.assertEqual(filtered,ordinary+"&subscribersOnly=true")
        page=MagicMock(url=filtered)
        toggle=page.get_by_text.return_value.filter.return_value
        toggle.count.return_value=1
        toggle.evaluate.return_value=True
        s.verify_filter(page,filtered,True)
        with self.assertRaises(ValueError):
            s.verify_filter(page,ordinary,False)
        toggle.evaluate.return_value=False
        with self.assertRaises(ValueError):
            s.verify_filter(page,filtered,True)
        page.url=ordinary
        with self.assertRaises(ValueError):
            s.verify_filter(page,filtered,True)

    def test_old_style(self):
        folder = "По старому стилю"
        first = s.date(2026,12,23)
        for subs, history in [(False, False), (True, False), (True, True)]:
            self.assertEqual(list(s.plan(folder,first+s.DAY,{},subs,history)), [first])
            url = s.report_url(folder, first, subs)
            self.assertIn("/editor/id/6b31224b28e5e74ab153053a/publications-stat?", url)
            self.assertEqual("subscribersOnly=true" in url, subs)

    def test_backfill(self):
        today=s.date(2026,12,19)
        self.assertEqual(sum(len(list(s.plan(f,today,{},True,True))) for f in s.CHANNELS),327)
        for f in s.CHANNELS:
            days=list(s.plan(f,today,{},True,True))
            if today <= s.HISTORY[f]:
                self.assertEqual(days, [])
                continue
            self.assertEqual(days[-1],s.HISTORY[f])
            self.assertEqual(days[0],today-s.DAY)
            files={(f,d,"subs"):("x","y") for d in days}
            self.assertEqual(list(s.plan(f,today,files,True,True)),[])
            self.assertEqual(list(s.plan(f,today,files,True)),days[:5])
            del files[f,days[-1],"subs"]
            self.assertEqual(list(s.plan(f,today,files,True,True)),[days[-1]])

    def test_same_day_two_audiences(self):
        with tempfile.TemporaryDirectory() as tmp:
            remote = Path(tmp) / "remote"
            cache = Path(tmp) / "cache"
            for repo in [remote, cache]:
                repo.mkdir()
                s.git(repo, "init", "--bare", "-b", "master")
            name = "Аналитика/Выгрузки/Барская воля/dzen_stat_2026-12-10_2026-12-10.xlsx"
            subname = name.replace(s.GENERAL,s.SUBS)
            key = ("Барская воля",s.START)
            with patch.object(s,"REMOTE",remote.as_uri()):
                blob=s.git(remote,"hash-object","-w","--stdin",data=b"all")
                s.git(remote,"update-index","--add","--cacheinfo","100644",blob,name)
                tree=s.git(remote,"write-tree")
                head=s.git(remote,"-c","user.name=Test","-c","user.email=test@localhost",
                           "commit-tree",tree,"-m","initial")
                s.git(remote,"update-ref","refs/heads/master",head)
                head=s.fetch(cache)
                sub=s.git(cache,"hash-object","-w","--stdin",data=b"subscribers")
                s.publish(cache,head,s.inventory(cache,head),{key+("subs",):(subname,sub)})
                self.assertEqual(s.inventory(cache,s.fetch(cache)),{key:(name,blob),key+("subs",):(subname,sub)})

    def test_interrupted_history(self):
        import sys
        import types
        from datetime import datetime
        today=s.date(2026,12,19)
        stored={}
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):
                return cls(2026,12,19,12,tzinfo=tz)
        browser=MagicMock()
        page=browser.return_value.__enter__.return_value.chromium.launch_persistent_context.return_value.new_page.return_value
        page.is_closed.return_value=False
        page.url="https://dzen.ru/"
        calls=[]
        def save(page,folder,day,path,subs):
            calls.append((folder,day,subs))
            if len(calls)==13 and len(stored)==10:
                raise KeyboardInterrupt()
            path.write_bytes(b"report")
        def commit(repo,head,files,changes,log):
            self.assertLessEqual(len(changes),10)
            stored.update(changes)
            return "head"
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules,
             {"playwright.sync_api":types.SimpleNamespace(sync_playwright=browser)}), \
             patch.object(s,"datetime",Clock), patch.object(s,"retry_fetch",return_value="head"), \
             patch.object(s,"inventory",side_effect=lambda *a:stored.copy()), patch.object(s,"git",return_value="blob"), \
             patch.object(s,"publish",side_effect=commit), patch.object(s,"download",side_effect=save):
            with self.assertRaises(KeyboardInterrupt):
                s.run(Path(tmp),lambda m:None,True)
            self.assertEqual(len(stored),10)
            calls.clear()
            self.assertEqual(s.run(Path(tmp),lambda m:None,True),0)
            self.assertEqual(len(calls),317)
            self.assertTrue(all(x[2] for x in calls))
            self.assertEqual(len(stored),327)
            calls.clear()
            s.run(Path(tmp),lambda m:None,True)
            self.assertEqual(calls,[])
            for folder in s.CHANNELS:
                for day in s.plan(folder,today,{}):
                    stored[folder,day]=("general","blob")
            s.run(Path(tmp),lambda m:None)
            self.assertEqual([x[2] for x in calls],[False]*35+[True]*35)
