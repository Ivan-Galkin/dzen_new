import io
import json
import tempfile
import unittest
from unittest.mock import Mock, patch
import poster as p


def response(data):
    return io.BytesIO(json.dumps(data).encode())


class Bots(unittest.TestCase):
    def test_telegram_input_and_photo(self):
        crypto = Mock()
        crypto.CryptUnprotectData.return_value = (None, b"wrong")
        crypto.CryptProtectData.return_value = b"encrypted"
        api = Mock()
        api.open.side_effect = [response({"result": value}) for value in [
            {"id": 42}, {"type": "channel", "username": p.CHANNEL["telegram"][1:], "id": -9},
            {"can_post_messages": True}, {"message_id": 7}]]
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, "DATA", p.Path(tmp)), patch.dict(
                "sys.modules", win32crypt=crypto), patch.object(p, "prompt_token", return_value="123:example"):
            path = p.DATA / "telegram.bin"
            path.write_bytes(b"old")
            send = p.connect(api, "telegram")
            self.assertEqual(path.read_bytes(), b"encrypted")
            self.assertEqual(send("тест😀\n\nТекст", {"buffer": b"photo-bytes"}), 7)
            req = api.open.call_args.args[0]
            self.assertTrue(req.full_url.endswith("/sendPhoto"))
            self.assertIn(b"photo-bytes", req.data)
            self.assertIn("тест😀\n\nТекст".encode(), req.data)
            self.assertIn(b'name="caption_entities"', req.data)
            self.assertIn(b'[{"type": "bold", "offset": 0, "length": 6}]', req.data)

    def test_max(self):
        api = Mock()
        api.open.side_effect = [response(value) for value in [
            {"updates": [{"update_type": "bot_added", "chat_id": -5}]},
            {"type": "channel", "link": p.CHANNEL["max"]}, {"permissions": ["write"]},
            {"url": "https://iu.oneme.ru/uploadImage"}, {"photos": {"1": {"token": "image"}}},
            {"message": {"body": {"mid": "ok"}}}]]
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, "DATA", p.Path(tmp)), patch.object(
                p, "secret", return_value=("fake", {})), patch.object(p.time, "sleep"):
            send = p.connect(api, "max")
            self.assertEqual(send("Я & ты\n\nТекст <1>", {"buffer": b"photo"}), "ok")
            self.assertTrue(api.open.call_args.args[0].full_url.endswith("messages?chat_id=-5"))

            payload = json.loads(api.open.call_args.args[0].data)
            self.assertEqual(payload["format"], "html")
            self.assertEqual(payload["text"], "<b>Я &amp; ты</b>\n\nТекст &lt;1&gt;")

    def test_max_long_caption(self):
        footer = "\n\nДочитать рассказ в Дзене → https://dzen.ru/a/abc"
        post = p.max_caption("Название\n\n" + "&" * 3900 + footer)
        self.assertLessEqual(len(post.encode("utf-16-le")), 8000)
        self.assertTrue(post.endswith("&amp;…" + footer))

    def test_max_at_limit(self):
        footer = "\n\nДочитать рассказ в Дзене → https://dzen.ru/a/abc"
        text = "Заголовок\n\n".ljust(4000 - len(footer), "я") + footer
        post = p.max_caption(text)
        self.assertEqual(len(post), 4000)
        self.assertTrue(post.startswith("<b>Заголовок</b>\n\n"))
        self.assertTrue(post.endswith("…" + footer))

    def test_max_rejection(self):
        for status in (400, 503):
            api = Mock()
            failure = p.HTTPError(p.MAX + "/messages", status, "", {},
                                  response({"code": "proto.payload"}))
            api.open.side_effect = [
                response({"updates": [{"update_type": "bot_added", "chat_id": -5}]}),
                response({"type": "channel", "link": p.CHANNEL["max"]}),
                response({"permissions": ["write"]}),
                response({"url": "https://iu.oneme.ru/uploadImage"}),
                response({"photos": {"1": {"token": "image"}}}),
                failure, response({"message": {"body": {"mid": "ok"}}})]
            with tempfile.TemporaryDirectory() as tmp, patch.object(p, "DATA", p.Path(tmp)), patch.object(
                    p, "secret", return_value=("fake", {})), patch.object(p.time, "sleep"):
                send = p.connect(api, "max")
                if status == 503:
                    with self.assertRaises(p.Rejected):
                        send("тест", {"buffer": b"photo"})
                    self.assertEqual(api.open.call_count, 6)
                    continue
                self.assertEqual(send("тест", {"buffer": b"photo"}), "ok")
                payload = json.loads(api.open.call_args.args[0].data)
                self.assertNotIn("format", payload)
                self.assertEqual(payload["text"], "тест")
                self.assertEqual(payload["attachments"][0]["payload"]["token"], "image")

    def test_network(self):
        api = Mock()
        api.open.side_effect = p.socket.gaierror("private")
        with self.assertRaises(p.Problem) as err:
            p.request(api, p.MAX + "/me")
        self.assertIn("DNS", str(err.exception))
        self.assertNotIn("private", str(err.exception))

    def test_input(self):
        self.assertEqual(p.normalize_token(" \u200b«123:ab_cd-X»\r\n"), "123:ab_cd-X")
        self.assertFalse(p.token_error("123:ab_cd-X", True))
        self.assertFalse(p.token_error("abc.abc-123=", False))
        for raw in ("", "\x16", "token key", "abc\n123", "тест"):
            for tg in (True, False):
                self.assertTrue(p.token_error(raw, tg))

    def test_existing_channel(self):
        for link in (p.CHANNEL["max"], "https://max.ru/other"):
            api = Mock()
            api.open.side_effect = [response(value) for value in [
                {"updates": []}, {"chat_id": -523, "type": "channel", "link": link},
                {"permissions": ["write"]}]]
            with tempfile.TemporaryDirectory() as tmp, patch.object(p, "DATA", p.Path(tmp)), patch.object(
                    p, "secret", return_value=("fake", {})), patch("builtins.input", return_value="https://web.max.ru/-523"):
                if link == p.CHANNEL["max"]:
                    self.assertTrue(callable(p.connect(api, "max")))
                    self.assertEqual((p.DATA / (p.MAX_KEY + "-id.txt")).read_text(), "-523")
                else:
                    with self.assertRaises(p.Problem):
                        p.connect(api, "max")
                    self.assertFalse(list(p.DATA.iterdir()))

    def test_max_denied_membership(self):
        for status, test in [("active", True), ("active", False), ("removed", True), (None, True)]:
            with tempfile.TemporaryDirectory() as tmp, patch.object(p, "DATA", p.Path(tmp)), patch.object(
                    p, "secret", return_value=("fake", {"user_id": 2})), patch.object(p, "request") as req, patch.object(p.time, "sleep"):
                (p.DATA / (p.MAX_KEY + "-id.txt")).write_text("-5")
                refusal = p.Rejected("HTTP 403 от platform-api2.max.ru — chat.denied")
                req.side_effect = [{"type": "channel", "link": p.CHANNEL["max"], "status": status},
                                   refusal, {"url":"https://iu.oneme.ru/uploadImage"},
                                   {"photos":{"1":{"token":"fake"}}}, refusal]
                if test and status == "active":
                    send = p.connect(None, "max", test=test)
                    with self.assertRaises(p.Rejected):
                        send("тест", {})
                    with self.assertRaises(p.BeforePost):
                        send("тест", {})
                    self.assertEqual(req.call_count, 5)
                else:
                    with self.assertRaises(p.Problem):
                        p.connect(None, "max", test=test)
                    self.assertLessEqual(req.call_count, 2)
