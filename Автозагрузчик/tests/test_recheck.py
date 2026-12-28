from unittest import TestCase
from unittest.mock import Mock
from recheck import inspect_draft
from rich_text import difference


class Recheck(TestCase):
    def test_differences(self):
        body = Mock()
        expected = [["", [["Текст", "b"]]]]
        for value, reason in [([], "пусто"), (expected, ""), ([["", [["Текст", ""]]]], "оформление"),
                              ([["", [["Текст", "href=other"]]]], "ссылки"),
                              ([["", [["Тек", "b"]]]], "позиции")]:
            body.evaluate.return_value = value
            self.assertIn(reason, difference(body, expected))
        body.evaluate.return_value = expected
        self.assertEqual(difference(body, expected), "")

    def test_wrong_address(self):
        studio = Mock()
        self.assertTrue(inspect_draft(studio, {"draft_url":"https://example.org"}, None))
        studio.page.goto.assert_not_called()
