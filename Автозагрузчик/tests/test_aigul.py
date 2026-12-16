import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch, Mock

from playwright.sync_api import sync_playwright
from daily import remember_queue, run_channel
from storage import Journal
from scanner import scan
from studio import Studio
from pilot import channel_label, editors
from test_title import HTML, NAME


class Aigul(TestCase):
    def test_old_editor_does_not_block_new_stories(self):
        root=Path(os.environ.get("DZEN_TEST_SOURCE",Path(__file__).resolve().parents[2]))
        channel=dict(id="aigul",name=NAME,folder=NAME,source="queue",resume_from=82,
                     studio_url="https://dzen.ru/profile/editor/aigul_stories")
        items=[a for a in scan(root,channel) if a.number in {"80","81","82","83"}]
        self.assertEqual([a.number for a in items],["80","81","82","83"])
        with TemporaryDirectory() as tmp, sync_playwright() as pw:
            journal=Journal(Path(tmp)/"test.db")
            self.addCleanup(journal.db.close)
            remember_queue(journal.db,"aigul",items[:2])
            with journal.db:
                for number,status in [("80","pending"),("81","draft_review")]:
                    journal.db.execute("INSERT INTO publications(channel,number,status,draft_url,error) VALUES(?,?,?,?,?)",
                        ("aigul",number,status,"https://dzen.ru/old","Редактор содержит другой заголовок"))
            browser=pw.chromium.launch()
            ctx=browser.new_context()
            visits=[]
            def respond(route):
                visits.append(route.request.url)
                route.fulfill(body=HTML.replace(NAME,"Тетя Айгуль | Рецепты и истории с Юга"),
                              content_type="text/html; charset=utf-8")
            ctx.route("**/*",respond)
            created=[]
            def create(studio,menu):
                url="https://dzen.ru/profile/editor/id/"+("a"*24)+"/"+str(len(created)+1).zfill(24)+"/edit"
                created.append(url)
                studio.page=ctx.new_page()
                studio.page.goto(url)
                return url
            with patch("daily.scan",return_value=items),patch.object(Studio,"open_menu"),patch.object(Studio,"create",create),patch("builtins.input",side_effect=AssertionError("unexpected prompt")):
                for expected in (2,0):
                    counts=run_channel(root,Path(tmp),journal,channel,ctx,[])
                    self.assertEqual(counts["создано"],expected)
                    self.assertEqual(counts["ошибки"],0)
                    self.assertEqual(counts["ранее на проверке"],2)
            self.assertEqual(len(created),2)
            self.assertNotIn("https://dzen.ru/old",visits)
            for n in ("82","83"):
                self.assertEqual(journal.row("aigul",n)["status"],"verified")
            browser.close()

    def test_missing_channel_stops_without_input(self):
        self.assertFalse(channel_label(NAME).match("Тётя Айгуль другая"))
        page=Mock(url="https://dzen.ru/a")
        with patch("pilot.expect",side_effect=AssertionError()),patch("builtins.input",side_effect=AssertionError()):
            with self.assertRaisesRegex(ValueError,"Не подтверждён"):
                editors(page,page.url,NAME)
