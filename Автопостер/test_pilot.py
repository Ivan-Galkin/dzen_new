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

    def test_slots(self):
        self.env["GITHUB_EVENT_NAME"] = "schedule"
        for cron, h in c.CRONS.items():
            send = Mock(return_value="ok")
            self.env["EVENT_CRON"] = cron
            with patch.dict(c.os.environ,self.env), patch.object(c,"sender",return_value=send), patch.object(c,"datetime") as dt, patch.object(c.time,"sleep") as sleep:
                dt.side_effect = datetime
                dt.now.return_value = c.due(h)-c.timedelta(minutes=23)
                self.assertEqual(c.run(), 0)
                sleep.assert_called_once_with(1380)
                self.assertEqual(send.call_count, 2)
                self.assertTrue(send.call_args.args[0].endswith(c.SLOTS[h][1]))

    def test_delay(self):
        self.env.update(GITHUB_EVENT_NAME="schedule", EVENT_CRON="37 3 14 12 *")
        for minutes in (45, 60, 61):
            send = Mock(return_value="ok")
            with patch.dict(c.os.environ,self.env), patch.object(c,"sender",return_value=send), patch.object(c,"datetime") as dt:
                dt.side_effect = datetime
                dt.now.return_value = c.due(7)+c.timedelta(minutes=minutes)
                if minutes <= 60:
                    self.assertEqual(c.run(), 0)
                    self.assertEqual(send.call_count, 2)
                else:
                    with self.assertRaises(c.p.Problem):
                        c.run()
                    send.assert_not_called()
