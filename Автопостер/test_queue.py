import base64
import json
import unittest
from unittest.mock import patch, Mock
import queue_cloud as q


class Routing(unittest.TestCase):
    def test_seven(self):
        self.assertEqual(len(q.CHANNELS), 7)
        keys = set()
        for i, channel in enumerate(q.CHANNELS, 1):
            url = "https://dzen.ru/a/example"
            name = q.key(channel, url)
            keys.add(name)
            job = dict(channel=channel, url=url, to={"max":str(-i),"telegram":str(-100-i)},
                       bots={"max":1,"telegram":2}, max=url, telegram=url, at=100,
                       photo=base64.b64encode(b"\xff\xd8test\xff\xd9").decode())
            data = base64.b64encode(json.dumps(job).encode()).decode()
            with self.assertRaises(q.p.Problem):
                q.unpack(data, name+"0")
            env = dict(GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_RUN_ATTEMPT="1", QUEUE_KEY=name,
                       ARTICLE=data[:120], ARTICLE_1=data[120:], PILOT_TG="fake", PILOT_MAX="fake")
            with patch.dict(q.os.environ,env), patch.object(q.time,"time",return_value=101), patch.object(
                    q.p,"request",side_effect=[{"user_id":1},{"result":{"id":2}}]), patch.object(
                    q.p,"connect",return_value=Mock(return_value="mock")) as connect:
                self.assertEqual(q.deliver(), 0)
                self.assertEqual([c.kwargs["destination"] for c in connect.call_args_list], list(job["to"].values()))
                q.os.environ["GITHUB_RUN_ATTEMPT"]="2"
                with self.assertRaises(q.p.Problem):
                    q.deliver()
        self.assertEqual(len(keys),7)
