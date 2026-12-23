import io
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import series as s
import poster as p
from queue_cloud import unpack


class Queue(unittest.TestCase):
    def test_all(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(p,"DATA",Path(tmp)):
            hub=object.__new__(s.Hub)
            secrets={}
            timers={}
            def api(route,*args):
                if route.startswith("environments/"):
                    mins=int(args[-1].split("=")[1])
                    timers[route.split("/")[1]]=mins
                    return {"protection_rules":[{"wait_timer":mins}]}
                if route.endswith("/dispatches"):
                    self.assertEqual(len(s.json.loads(args[-1].split("=")[1])),7)
                    self.batch=args[-3].split("=")[1]
                    return {}
                if "runs?" in route:
                    return {"workflow_runs":[{"display_title":"Dzen queue "+self.batch,"html_url":"mock","id":123}]}
                if "pending_deployments" in route:
                    return [dict(environment={"name":k},wait_timer=v,wait_timer_started_at="now") for k,v in timers.items()]
                return {"status":"waiting"}
            def call(*args,data):
                secrets[args[-1]]=data
            hub.api=api
            hub.call=call
            buf=io.BytesIO()
            Image.new("RGB",(360,201)).save(buf,"JPEG")
            jobs={}
            for index,code in enumerate(s.CHANNELS,1):
                url="https://dzen.ru/a/test"+str(index)
                when=p.scheduled("15 дек 07:00",p.datetime(2026,12,14,tzinfo=p.MSK))
                dest={"max":str(-index)}
                env=s.key(code,url)
                data=s.pack(code,url,(when,"title",dict(max=url),buf.getvalue()),dest,dict(max=1))
                self.assertEqual(unpack(data,env)[0]["to"],dest)
                jobs[env]=(when.timestamp(),data,code)
            with patch.object(s.time,"time",return_value=when.timestamp()-7200),patch.object(s.time,"sleep"):
                hub.queue(jobs)
            self.assertEqual(set(secrets),set(jobs))
            self.assertEqual(len(list(Path(tmp).iterdir())),7)

class Covers(unittest.TestCase):
    def test_large_and_fallback(self):
        from unittest.mock import Mock
        src = "https://avatars.dzeninfra.ru/get-zen_doc/123/item/scale_360"
        ctx = Mock()
        def respond(url, timeout):
            buf = io.BytesIO()
            size = (1440,810) if url.endswith("/orig") else (360,201)
            Image.effect_noise((size[0]//3,size[1]//3),35).resize(size).save(buf,"JPEG",quality=95)
            return Mock(ok=True,body=lambda:buf.getvalue())
        ctx.request.get.side_effect = respond
        cover,size=p.cover(ctx,[src])
        self.assertEqual(size,(1440,810))
        url="https://dzen.ru/a/example"
        data=s.pack("aigul",url,(p.datetime.now(p.MSK),"title",dict(max=url),cover),dict(max="-1"),dict(max=2))
        self.assertTrue(47000 < len(data) <= 8*47000)
        _,photo=unpack(data,s.key("aigul",url))
        width,height=Image.open(io.BytesIO(photo["buffer"])).size
        self.assertGreaterEqual(width,960)
        self.assertEqual(width*9,height*16)
        ctx.request.get.side_effect = [TimeoutError(),respond(src,1)]
        self.assertEqual(p.cover(ctx,[src])[1],(360,201))


class Recovery(unittest.TestCase):
    def test_part_links_in_second_chapters(self):
        cases = [
            ("Маменька велела", 186, "Свеча погасла, и на кухне стало темно. Вера слышала, как в темноте"),
            ("Барская воля", 119, "— Рассказывай по порядку, Кирюша, — попросила я. Шёл декабрь тысяча"),
            ("Анастасия Лазурная", 118, "Архив районного суда помещался в подвале, за железной дверью. Архивариус"),
        ]
        for folder, number, opening in cases:
            with self.subTest(folder=folder):
                path = p.ROOT / folder / f"Рассказ-{number}-2_ГОТОВО-К-ВСТАВКЕ.md"
                expected = path.read_text(encoding="utf-8-sig")
                title = expected.splitlines()[0]
                row = title + "\nНачало истории здесь: https://dzen.ru/a/first\n" + opening
                raw, start = p.find_source(p.read_sources(folder), row, title)
                self.assertEqual(raw, expected)
                url = "https://dzen.ru/a/second"
                for text in p.previews(raw, title, start, url).values():
                    self.assertTrue(text.startswith(title + "\n\n" + opening[:30]))
                    self.assertTrue(text.endswith(url))
                    self.assertNotIn("вставить ссылку", text)

    def test_chapters(self):
        folder = "Маменька велела"
        sources = [(raw,start) for raw,start in p.read_sources(folder)
                   if raw.startswith("Певунью к Святкам пустили в торг")]
        self.assertEqual(len(sources),2)
        for raw,start in sources:
            title=raw.splitlines()[0]
            opening = "Был Васильев вечер" if title.endswith("Глава 2") else "Футляр от гитары"
            self.assertTrue(start.startswith(opening))
            row=title+"\nНачало истории здесь: https://dzen.ru/a/first\n"+start+"..."
            self.assertEqual(p.find_source(sources,row,title),(raw,start))
            for text in p.previews(raw,title,start,"https://dzen.ru/a/test").values():
                self.assertNotIn("вставить ссылку",text)
                self.assertIn(opening,text)

    def test_resume_and_retry(self):
        import queue_cloud as q
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp, patch.object(p,"DATA",Path(tmp)),patch.object(s.time,"sleep"):
            hub=object.__new__(s.Hub)
            data="x"*94001
            env="dz-test"
            jobs={env:(s.time.time()+3610,data,"story")}
            hub.api=Mock(return_value={"protection_rules":[{"wait_timer":60}]})
            hub.call=Mock(side_effect=p.Problem("обрыв связи"))
            with self.assertRaises(p.Problem):
                hub.queue(jobs)
            self.assertTrue(s.unfinished(env).exists())
            self.assertFalse((p.DATA/env).exists())
            self.assertEqual(hub.call.call_count,4)
            hub.api.side_effect=[
                {"protection_rules":[{"wait_timer":60}]},{},
                {"workflow_runs":[{"display_title":"Dzen queue "+"b"*16,"id":4,"html_url":"mock"}]},
                {"status":"waiting"},[dict(environment={"name":env},wait_timer_started_at="now",wait_timer=60)]]
            hub.call=Mock(side_effect=[None,p.Problem("обрыв связи"),None,None])
            with patch.object(s.uuid,"uuid4",return_value=Mock(hex="b"*32)):
                hub.queue(jobs)
            self.assertFalse(s.unfinished(env).exists())
            self.assertTrue((p.DATA/env).exists())
            self.assertEqual(hub.call.call_args_list[1],hub.call.call_args_list[2])
            self.assertEqual(hub.call.call_count,4)
            with self.assertRaises(p.Problem):
                hub.queue(jobs)
            self.assertEqual(hub.call.call_count,4)
            saved={call.args[2].removeprefix("DZEN_"):call.kwargs["data"].decode()
                   for call in hub.call.call_args_list}
            saved["ARTICLE_3"]="old"
            with patch.dict(q.os.environ,saved):
                self.assertEqual(q.read_payload(),data)
                q.os.environ["ARTICLE_1"]="broken"
                with self.assertRaises(p.Problem):
                    q.read_payload()

    def test_stderr_redacted(self):
        self.assertEqual(s.cli_reason(b"unexpected EOF secret-example",1),"обрыв связи")
        self.assertEqual(s.cli_reason(b"HTTP 502 secret-example",1),"HTTP 502")
