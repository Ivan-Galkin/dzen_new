import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from studio import Studio


class Routes(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        channels = json.loads((root / "config.example.json").read_text(encoding="utf-8"))["channels"]
        channel = next(c for c in channels if c["id"] == "stariy_stil")
        self.studio = Studio(Mock(), channel, root)
        self.page = self.studio.page
        self.by_id = "https://dzen.ru/profile/editor/id/6b31224b28e5e74ab153053a/publications"
        self.alias = "https://dzen.ru/profile/editor/stariy_stil/publications"

    @patch("studio.expect")
    def test_both_routes_require_visible_channel(self, expect):
        for url in (self.by_id, self.alias + "/?tab=drafts#list"):
            self.page.url = url
            self.studio.listing()
            self.assertEqual(self.page.goto.call_args.args[0], self.by_id)
        self.assertEqual(expect.return_value.to_be_visible.call_count, 2)

    @patch("studio.expect")
    def test_retry_alias(self, expect):
        def go(url, **kwargs):
            self.page.url = self.alias if url == self.alias else "https://dzen.ru/profile/editor/"
        self.page.goto.side_effect = go
        self.studio.listing()
        self.assertEqual(self.page.goto.call_count, 2)

    @patch("studio.expect")
    def test_assisted_selection(self, expect):
        self.page.url = "https://dzen.ru/"
        with patch("builtins.input", side_effect=lambda prompt: setattr(self.page, "url", self.alias)):
            self.studio.listing()
        expect.return_value.to_be_visible.assert_called_once()

    @patch("builtins.input", return_value="")
    def test_wrong_channel_and_login(self, prompt):
        self.studio.context.pages = []
        self.page.url = self.by_id.replace("6b31", "aaaa") + "?token=secret"
        with self.assertRaisesRegex(ValueError, "перенаправил") as error:
            self.studio.listing()
        self.assertNotIn("secret", str(error.exception))
        self.page.url = "https://passport.yandex.ru/auth"
        with self.assertRaisesRegex(ValueError, "вход"):
            self.studio.listing()
        with self.assertRaises(ValueError):
            self.studio.check_editor(self.by_id.replace("6b31", "aaaa").replace("publications", "b"*24 + "/edit"))
