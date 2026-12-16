import os
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright
from parser import parse
from rich_text import DraftContentMismatch, write_rich
from pilot import editors, paragraphs

URL = "https://dzen.ru/profile/editor/id/" + "a"*24 + "/" + "b"*24 + "/edit"
NAME = "Тётя Айгуль"
HTML = """<strong>Тётя Айгуль</strong><p>Сохранено меньше минуты назад</p>
<div contenteditable=true><div class=public-DraftStyleDefault-block><br></div></div>
<div contenteditable=true><div class=public-DraftStyleDefault-block><br></div></div>
<script>
const [title,body]=document.querySelectorAll('[contenteditable]');
if(sessionStorage.title)title.innerHTML=sessionStorage.title;
if(sessionStorage.body)body.innerHTML=sessionStorage.body;
title.oninput=()=>{
  title.firstChild.textContent=title.innerText.trim().slice(0,Number(sessionStorage.limit||150));
  sessionStorage.title=title.innerHTML;
};
body.onpaste=e=>{
  e.preventDefault();
  const doc=new DOMParser().parseFromString(e.clipboardData.getData('text/html'),'text/html');
  for(const el of doc.querySelectorAll('p'))el.className='public-DraftStyleDefault-block';
  body.innerHTML=doc.body.innerHTML;
  sessionStorage.body=body.innerHTML;
  sessionStorage.pastes=Number(sessionStorage.pastes||0)+1;
};
</script>"""


class TitleTest(unittest.TestCase):
    def test_title_only(self):
        root = Path(os.environ.get("DZEN_TEST_SOURCE",Path(__file__).resolve().parents[2]))
        article=parse((root/NAME/"Рассказ-80.md").read_text(encoding="utf-8-sig"),keep_prompts=True)
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page()
            page.route("**/*",lambda r:r.fulfill(body=HTML,content_type="text/html; charset=utf-8"))
            page.goto(URL)
            with self.assertRaisesRegex(DraftContentMismatch,"Текст и форматирование сохранены"):
                write_rich(page,URL,article,NAME,False)
            self.assertEqual(page.evaluate("sessionStorage.pastes"),"1")
            with self.assertRaises(DraftContentMismatch):
                write_rich(page,URL,article,NAME,True)
            self.assertEqual(page.evaluate("sessionStorage.pastes"),"1")
            page.evaluate("sessionStorage.removeItem('body')")
            page.reload()
            with self.assertRaisesRegex(DraftContentMismatch,"Текст и форматирование сохранены"):
                write_rich(page,URL,article,NAME,True)
            self.assertEqual(page.evaluate("sessionStorage.pastes"),"2")
            page.evaluate("sessionStorage.clear();sessionStorage.limit=300")
            page.reload()
            write_rich(page,URL,article,NAME,False)
            self.assertEqual(paragraphs(editors(page,URL,NAME)[0]),[article.title])
            browser.close()

    def test_recover_same_url(self):
        from daily import run_channel
        from scanner import Item
        from storage import Journal
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        root = Path(os.environ.get("DZEN_TEST_SOURCE",Path(__file__).resolve().parents[2]))
        path = root/NAME/"Рассказ-80.md"
        article = parse(path.read_text(encoding="utf-8-sig"),keep_prompts=True)
        channel = dict(id="aigul",name=NAME,studio_url="https://dzen.ru/profile/editor/aigul_stories")
        item = Item("80","рассказ",path)
        with TemporaryDirectory() as tmp, sync_playwright() as pw, patch("daily.scan",return_value=[item]), patch("daily.Studio.create",side_effect=AssertionError("duplicate")):
            journal=Journal(Path(tmp)/"journal.sqlite")
            journal.observe("aigul",item,article,str(path.relative_to(root)))
            with journal.db:
                journal.db.execute("UPDATE publications SET status='draft_review',draft_url=?,error=?", (URL,"Редактор содержит другой заголовок"))
            browser=pw.chromium.launch()
            ctx=browser.new_context()
            ctx.route("**/*",lambda r:r.fulfill(body=HTML,content_type="text/html; charset=utf-8"))
            ctx.add_init_script("""if (!sessionStorage.title) {
                sessionStorage.title='<div class="public-DraftStyleDefault-block">'+%s+'</div>';
            }""" % repr(article.title[:150]))
            for i in range(2):
                counts=run_channel(root,Path(tmp),journal,channel,ctx,[])
                self.assertEqual(counts["проверить"],1)
                self.assertEqual(journal.row("aigul","80")["draft_url"],URL)
                self.assertIn("Текст и форматирование сохранены",journal.row("aigul","80")["error"])
                self.assertEqual(len(ctx.pages),1)
                self.assertEqual(ctx.pages[0].evaluate("sessionStorage.pastes"),"1")
            browser.close()
            journal.db.close()
