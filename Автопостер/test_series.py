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
