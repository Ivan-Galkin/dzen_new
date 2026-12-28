"""Visible Studio navigation. Learn the unlabelled + button from one owner click."""
import json
import re
import time
from urllib.parse import urlsplit

from playwright.sync_api import expect

from pilot import channel_label, draft_address, editors, fill_and_check
from rich_text import write_rich

EDIT = re.compile(r"https://dzen\.ru/profile/editor/id/([a-f0-9]{24})/([a-f0-9]{24})/edit")

# Record only the toolbar icon. No text input, session data or other clicks.
ICON = """button => {
    if (!button || (button.innerText || '').trim()) return null;
    const svg = button.querySelector('svg');
    return svg ? svg.outerHTML : null;
}"""


class Studio:
    def __init__(self, context, channel, state):
        self.context = context
        self.page = context.new_page()
        self.name = channel.get("studio_name", channel["name"])
        base = channel["studio_url"].rstrip("/").removesuffix("/publications")
        if not re.fullmatch(r"https://dzen\.ru/profile/editor/(?:id/)?[\w.-]+", base):
            raise ValueError("Укажите адрес главной страницы Студии канала")
        self.list_url = base + "/publications"
        self.icon_path = state / "create-button.json"
        self.editor_id = channel.get("editor_channel_id")
        self.state = state

        self.assist = channel.get("id") == "stariy_stil"
        self.list_urls = [self.list_url]
        if self.editor_id and re.fullmatch(r"[a-f0-9]{24}", self.editor_id):
            by_id = f"https://dzen.ru/profile/editor/id/{self.editor_id}/publications"
            if by_id != self.list_url:
                self.list_urls.insert(0 if channel.get("id") == "stariy_stil" else 1, by_id)

    def on_list(self):
        return self.page.url.split("#")[0].split("?")[0].rstrip("/") in self.list_urls

    def require_list(self):
        if not self.on_list():
            actual = urlsplit(self.page.url)
            host = actual.hostname or "неизвестный сайт"
            if host.startswith(("passport.", "sso.")) or actual.path.startswith(("/auth", "/login", "/captcha")):
                raise ValueError(f"Запрошен вход или проверка на {host}. Проверьте профиль Студии.")
            path = actual.path if host == "dzen.ru" and actual.path.startswith("/profile/editor/") else ""
            raise ValueError(f"Не открылся список публикаций «{self.name}». Дзен перенаправил на {host}{path}")
        expect(self.page.get_by_text(channel_label(self.name)).filter(visible=True).first).to_be_visible(timeout=30000)

    def listing(self):
        for url in self.list_urls:
            response = self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            if self.on_list() and (response is None or response.ok):
                break
            actual = urlsplit(self.page.url)
            if actual.hostname != "dzen.ru" or actual.path.startswith(("/auth", "/login", "/captcha")):
                break
        if self.assist and (not self.on_list() or (response is not None and not response.ok)):
            self.page.bring_to_front()
            self.page.goto("https://dzen.ru/profile/editor", wait_until="domcontentloaded", timeout=60000)
            input(f"В этом браузере выберите «{self.name}», откройте «Публикации» и нажмите Enter в консоли. "
                  "Не создавайте статью вручную. ")
            self.page.wait_for_timeout(500)
            if not self.on_list():
                for tab in reversed(self.context.pages):
                    if not tab.is_closed() and tab.url.split("?")[0].rstrip("/") in self.list_urls:
                        self.page = tab
                        break
            self.page.bring_to_front()
            self.require_list()
            return
        if self.on_list() and response is not None and not response.ok:
            raise ValueError(f"Студия не открыла список публикаций (HTTP {response.status})")
        self.require_list()

    def open_menu(self):
        self.listing()
        menu = self.page.get_by_text("Написать статью", exact=True).filter(visible=True)
        labelled = self.page.get_by_role("button", name="+", exact=True)
        if labelled.count() == 1:
            labelled.click()
            expect(menu).to_be_visible(timeout=10000)
            return menu
        signature = json.loads(self.icon_path.read_text(encoding="utf-8")) if self.icon_path.exists() else None
        buttons = self.page.locator('button:visible,[role="button"]:visible')
        if signature:
            matches = buttons.evaluate_all("(bs,s)=>bs.map((b,i)=>("+ICON+")(b)===s?i:-1).filter(i=>i>=0)",signature)
            if len(matches)==1:
                buttons.nth(matches[0]).click()
                expect(menu).to_be_visible(timeout=10000)
                return menu
        self.page.evaluate("""() => {
          window.dzenCreateIcon = null;
          document.addEventListener('click', e => {
            window.dzenCreateIcon = ("""+ICON+""")(e.target.closest('button,[role=button]') || e.target.closest('svg')?.parentElement);
          }, {capture:true, once:true});
        }""")
        self.page.bring_to_front()
        print(f"Настройка кнопки в канале «{self.name}»: один раз нажмите + вверху. Программе нужен только открытый список действий.", flush=True)
        expect(menu).to_be_visible(timeout=180000)
        signature = self.page.evaluate("window.dzenCreateIcon")
        if signature:
            self.icon_path.write_text(json.dumps(signature), encoding="utf-8")
        return menu

    def create(self, menu):
        self.require_list()
        before = {p: p.url for p in self.context.pages}
        menu.click()
        until = time.monotonic()+45
        while time.monotonic()<until:
            found = [p for p in self.context.pages if before.get(p)!=p.url and EDIT.fullmatch(draft_address(p.url))]
            if len(found)==1:
                self.page = found[0]
                # The initial editor route can redirect to the assigned draft.
                expect(self.page.get_by_text(channel_label(self.name)).filter(visible=True).first).to_be_visible(timeout=30000)
                fields = self.page.locator('[contenteditable="true"]:visible').filter(has=self.page.locator('.public-DraftStyleDefault-block'))
                expect(fields).to_have_count(2, timeout=30000)
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    url = draft_address(self.page.url)
                    self.page.wait_for_timeout(650)
                    if draft_address(self.page.url) == url and EDIT.fullmatch(url):
                        break
                else:
                    raise ValueError("Редактор продолжает перенаправлять страницу")

                self.check_editor(url)
                return url
            if len(found)>1:
                raise ValueError("Открылось несколько редакторов")
            self.page.wait_for_timeout(200)
        raise ValueError("Не получен адрес нового черновика")

    def check_editor(self, url):
        match = EDIT.fullmatch(draft_address(url))
        if not match or (self.editor_id and match[1]!=self.editor_id):
            raise ValueError("Адрес редактора не соответствует каналу")
        editors(self.page, url, self.name)

    def write(self, url, article, resume):
        self.check_editor(url)
        plain = self.page.evaluate("""html => {
            const doc = new DOMParser().parseFromString(html,'text/html');
            return [...doc.body.children].every(p=>p.tagName==='P' && !p.children.length);
        }""", article.html())
        if plain:
            fill_and_check(self.page, url, article, resume, lambda: None, self.name)
        else:
            write_rich(self.page, url, article, self.name, resume)

