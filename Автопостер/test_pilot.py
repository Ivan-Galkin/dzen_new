from datetime import datetime
import unittest
from unittest.mock import patch, Mock
import io
from PIL import Image
import cloud_pilot as c
from setup_pilot import encode


class Pilot(unittest.TestCase):
    def setUp(self):
        self.env = {"GITHUB_EVENT_NAME": "workflow_dispatch"}
        for h, (title, link) in c.SLOTS.items():
            b = io.BytesIO()
            Image.new("RGB", (360, 201)).save(b, "JPEG")
            self.env[f"PILOT_{h:02}"] = encode(h, dict.fromkeys(["max","telegram"], title+"\n\nтекст "+link), b.getvalue())

    def test_manual(self):
        send = Mock()
        with patch.dict(c.os.environ, self.env), patch.object(c, "sender", return_value=send):
            self.assertEqual(c.run(), 0)
            send.assert_not_called()

    def test_timing(self):
        for h, target in [(7, 10000), (10, 10300)]:
            self.env.update(PILOT_BATCH="10000-10300", PILOT_SLOT=str(h), GITHUB_RUN_ATTEMPT="1")
            for delay in (-91, -10, 0, 3600, 3601):
                send = Mock(return_value="ok")
                with patch.dict(c.os.environ,self.env), patch.object(c,"sender",return_value=send), patch.object(c.time,"time",return_value=target+delay), patch.object(c.time,"sleep"):
                    if -90 <= delay <= 3600:
                        self.assertEqual(c.run(), 0)
                        self.assertEqual(send.call_count, 2)
                        self.assertTrue(send.call_args.args[0].endswith(c.SLOTS[h][1]))
                    else:
                        with self.assertRaises(c.p.Problem):
                            c.run()
                        send.assert_not_called()

    def test_confirm(self):
        import setup_pilot as s
        import json
        for count in (1,2):
            waiting = []
            runs = []
            def reply(cmd, **kwargs):
                path = cmd[2]
                if "environments/" in path:
                    timer = int(cmd[-1].split("=")[1])
                    waiting.append(dict(environment=dict(name=path.split("/")[-1]),wait_timer=timer,wait_timer_started_at="now"))
                    data = dict(protection_rules=[dict(wait_timer=timer)])
                elif "dispatches" in path:
                    runs.append(dict(display_title="Dzen pilot "+cmd[-1].split("=")[1],id=42,html_url="test"))
                    data = {}
                elif "pending_deployments" in path:
                    data = waiting[:count]
                elif "runs?" in path:
                    data = dict(workflow_runs=runs)
                else:
                    data = dict(status="waiting")
                return Mock(returncode=0,stdout=json.dumps(data).encode())
            with patch.object(s,"cli",return_value="gh"), patch.object(s.subprocess,"run",side_effect=reply), patch.object(s.time,"sleep"):
                if count==1:
                    with self.assertRaises(c.p.Problem):
                        s.arm(False)
                else:
                    s.arm(False)
                self.assertEqual([i["wait_timer"] for i in waiting],[5,10])
