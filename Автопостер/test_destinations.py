from unittest import TestCase
from unittest.mock import patch
import destinations as d


class Addresses(TestCase):
    def test_all(self):
        self.assertEqual(len(d.defaults()),7)
        self.assertEqual(len(d.TELEGRAM),7)
        self.assertEqual(len(d.MAX_PUBLIC),4)
        for code in d.CHANNELS:
            for service in ("max","telegram"):
                chat = dict(type="channel",title="Дзен — "+d.CHANNELS[code][0])
                if service=="max" and code in d.MAX_PUBLIC:
                    chat["link"]="https://max.ru/"+d.MAX_PUBLIC[code]
                if service=="telegram" and code in d.TELEGRAM:
                    chat["username"]=d.TELEGRAM[code][1:]
                self.assertTrue(d.matches(service,code,chat))
                self.assertFalse(d.matches(service,code,dict(chat,type="group")))
        self.assertFalse(d.matches("max","zzi",dict(type="channel",title="Тётя Айгуль")))
        self.assertFalse(d.matches("telegram","aigul",dict(type="channel",title="ЖЖИ")))
        self.assertEqual(d.tg_id("https://t.me/c/123456/7"),"-100123456")
        with self.assertRaises(d.p.Problem):
            d.tg_id("https://t.me/+fake")
        with patch.object(d.p,"request",return_value={"result":[{"my_chat_member":{"chat":{
                "id":-100123456,"type":"channel","username":"aigul_dzen","title":"Дзен | Тетя Айгуль"}}}]}):
            self.assertEqual(d.choose("telegram","aigul",d.discover(None,"telegram","fake")),"-100123456")

    def test_missing_link(self):
        chat = dict(type="channel", title="Дзен | Советская кухня")
        self.assertTrue(d.title_only("max","kuhnya",chat))
        self.assertFalse(d.title_only("max","kuhnya",dict(chat,link="https://max.ru/other")))
        self.assertFalse(d.title_only("max","mamenka",chat))
        self.assertEqual(d.defaults()["aigul"]["telegram"],"@aigul_dzen")
        self.assertFalse(d.matches("telegram","aigul",dict(type="channel",title="Айгуль")))

    def test_italic_and_telegram(self):
        self.assertEqual(d.tg_id("https://web.telegram.org/k/#-987654"),"-100987654")
        start="*Шестнадцать лет бабка Мавра прятала бумагу, которую не"
        row="Заголовок\n"+start[1:]+" умела прочесть."
        self.assertEqual(d.p.find_source([("text",start)],row,"Заголовок")[0],"text")
        with self.assertRaises(d.p.Problem):
            d.p.find_source([("text",start)]*2,row,"Заголовок")

    def test_only_retry_reads(self):
        from unittest.mock import MagicMock
        api=MagicMock()
        api.open.side_effect=[d.p.ssl.SSLEOFError(),d.p.ssl.SSLEOFError(),d.p.ssl.SSLEOFError()]
        with patch.object(d.p.time,"sleep"), self.assertRaises(d.p.Problem):
            d.p.request(api,"https://example.org")
        self.assertEqual(api.open.call_count,3)
        api.open.side_effect=d.p.ssl.SSLEOFError()
        with self.assertRaises(d.p.Problem):
            d.p.request(api,"https://example.org",method="POST")
        self.assertEqual(api.open.call_count,4)
