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

    def test_spacing_and_formatting(self):
        from rich_text import content_matches
        body = Mock()
        expected = [["", [["Один ", "b"], ["два", "href=https://example.org"]]], ["", [["Три", ""]]]]
        equivalent = [["", [["  Один", "b"], ["   ", ""], ["два", "href=https://example.org"]]],
                      ["", [["\n", ""]]], ["", [["Три ", ""]]]]
        body.evaluate.return_value = equivalent
        self.assertTrue(content_matches(body, expected))
        self.assertEqual(difference(body, expected), "")
        for bad in [
            [["", [["Один два Три", ""]]]],
            [["", [["Одиндва", ""]]], expected[1]],
            [["", [["Один ", "b"], ["два", "href=https://other.org"]]], expected[1]],
            [["", [["Один ", ""], ["два", "href=https://example.org"]]], expected[1]],
            [expected[0], ["H2", [["Три", ""]]]],
            [expected[0]],
        ]:
            body.evaluate.return_value = bad
            self.assertFalse(content_matches(body, expected))
            self.assertTrue(difference(body, expected))
