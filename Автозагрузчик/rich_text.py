class DraftContentMismatch(ValueError):
    pass


"""Read back text and semantic formatting from the source and a Draft.js editing surface."""
import re
import time

from playwright.sync_api import expect


SIGNATURE = r"""(field, html) => {
 const root = html === null ? field : new DOMParser().parseFromString(html,'text/html').body;
 const selector = html === null ? '.public-DraftStyleDefault-block' :
     'p,h1,h2,h3,h4,h5,h6,li,blockquote,pre,hr,td,th';
 const blocks = [...root.querySelectorAll(selector)].filter(el =>
     !el.querySelector(selector));
 return blocks.map(el => {
    const runs=[];
    function append(text, style) {
        text=text.replace(/\u00a0/g,' ');
        if (!text) return;
        const last=runs[runs.length-1];
        if(last && last[1]===style) last[0]+=text; else runs.push([text,style]);
    }
    function visit(node) {
        if(node.nodeType===3) {
            const marks=new Set();
            for(let e=node.parentElement;e && e!==root;e=e.parentElement){
                if(['B','STRONG'].includes(e.tagName)||['bold','700','800','900'].includes(e.style.fontWeight)) marks.add('b');
                if(['I','EM'].includes(e.tagName)||e.style.fontStyle==='italic') marks.add('i');
                if(e.tagName==='CODE') marks.add('code');
                if(e.tagName==='A') marks.add('href='+e.getAttribute('href'));
            }
            append(node.nodeValue,[...marks].sort().join('|'));
        } else if(node.nodeName==='BR') append('\n','');
        else node.childNodes.forEach(visit);
    }
    visit(el);
    let path=[];
    for(let e=el;e && e!==root;e=e.parentElement){
       if(/^(H[1-6]|UL|OL|LI|BLOCKQUOTE|PRE|TABLE|TR|TD|TH|HR)$/.test(e.tagName)) path.unshift(e.tagName);
    }
    return [path.join('/'),runs];
 });
}"""


def expected_signature(body, article):
    # Markdown emits a formatting newline after BR. It is not a second line break.
    return body.evaluate(SIGNATURE, article.html().replace("<br />\n", "<br />"))


def normalized(blocks):
    """Keep line boundaries, structural tags and marks on every non-space character."""
    result = []
    for path, runs in blocks:
        if "PRE" in path or any("code" in style.split("|") for _, style in runs):
            result.append((path, tuple(map(tuple, runs))))
            continue
        line = []
        space = False
        for text, style in runs:
            for token in re.findall(r"\r\n?|\n|[^\S\r\n]+|\S+", text):
                if token[0] in "\r\n":
                    if line:
                        result.append((path, tuple(line)))
                    line = []
                    space = False
                elif token.isspace():
                    space = True
                else:
                    if space and line:
                        line.append((" ", ""))
                    space = False
                    line.append((token, style))
        if line or path:
            result.append((path, tuple(line)))
    return result


def content_matches(body, expected):
    actual = body.evaluate(SIGNATURE, None)
    return bool(expected) and (actual == expected or normalized(actual) == normalized(expected))


def difference(body, expected):
    actual = body.evaluate(SIGNATURE, None)
    def text(block):
        return "".join(run[0] for run in block[1])
    if not actual or not any(text(b).strip() for b in actual):
        return "Поле текста пусто"
    expected, actual = normalized(expected), normalized(actual)
    if actual == expected:
        return ""
    left, right = ("\n".join(text(b) for b in blocks) for blocks in (expected, actual))
    if left.split() == right.split():
        reasons = []
        if [text(b) for b in expected] != [text(b) for b in actual]:
            reasons.append(f"границы строк и абзацев ({len(expected)} и {len(actual)} блоков)")
        def marks(blocks, links):
            return [(ch, tuple(m for m in style.split("|") if m.startswith("href=") == links and m))
                    for _, runs in blocks for value, style in runs for ch in value if not ch.isspace()]
        if marks(expected, True) != marks(actual, True):
            reasons.append("ссылки")
        if marks(expected, False) != marks(actual, False) or [p for p,_ in expected if p] != [p for p,_ in actual if p]:
            reasons.append("оформление")
        index = next((i for i, pair in enumerate(zip(expected, actual), 1) if pair[0] != pair[1]),
                     min(len(expected), len(actual)) + 1)
        return f"Слова совпали. Отличаются {', '.join(reasons) or 'структура или оформление'}, первый блок с отличием № {index}"
    index = next((i for i, (a, b) in enumerate(zip(left, right)) if a != b), min(len(left), len(right)))
    return f"Различается текст с позиции {index+1}. В исходнике {len(left)} знаков, в редакторе {len(right)}"


def title_state(title, wanted):
    from pilot import paragraphs
    parts = paragraphs(title)
    if parts == [wanted]:
        return wanted
    # Only accept a long, exact prefix. Never rewrite an author's title.
    if len(parts) == 1 and 120 <= len(parts[0]) < len(wanted) and wanted.startswith(parts[0]):
        return parts[0]
    raise DraftContentMismatch("Заголовок отличается от исходника. Текст оставлен без изменений")


def empty_body(body):
    return body.evaluate("""el => {
        const blocks = el.querySelectorAll('.public-DraftStyleDefault-block');
        return blocks.length === 1 && !el.textContent.trim() &&
          !el.querySelector('img,video,audio,iframe,figure,hr,table,[contenteditable=false]');
    }""")


def paste_body(page, url, name, article, expected, accepted):
    from pilot import editors, click_field, draft_address, paragraphs
    page.context.grant_permissions(["clipboard-read","clipboard-write"],origin="https://dzen.ru")
    for attempt in range(2):
        page.bring_to_front()
        click_field(page,url,1,name)
        title, body = editors(page,url,name)
        if paragraphs(title) != [accepted] or not empty_body(body):
            raise DraftContentMismatch("Редактор изменился перед вставкой. Повтор отменён")
        # A native paste runs the editor's HTML importer.
        body.evaluate("""async (el,html) => {
            const plain=new DOMParser().parseFromString(html,'text/html').body.textContent;
            await navigator.clipboard.write([new ClipboardItem({
              'text/html':new Blob([html],{type:'text/html'}),
              'text/plain':new Blob([plain],{type:'text/plain'})
            })]);
        }""",article.html())
        if draft_address(page.url)!=draft_address(url) or not empty_body(body) or paragraphs(title)!=[accepted]:
            raise DraftContentMismatch("Редактор изменился до вставки")
        if body.evaluate("el => el.contains(document.activeElement)"):
            page.keyboard.press("Control+v")
            deadline=time.monotonic()+12
            while time.monotonic()<deadline:
                if content_matches(body,expected):
                    return
                page.wait_for_timeout(200)
        if not empty_body(body):
            reason = difference(body, expected)
            if not reason:
                return
            raise DraftContentMismatch(reason + ". Черновик оставлен на проверку.")
    raise ValueError("Поле текста осталось пустым. Следующий запуск проверит этот же черновик.")


def write_rich(page, url, article, name, resume):
    from pilot import editors, paragraphs, click_field
    title, body = editors(page, url, name)
    expected = expected_signature(body, article)
    if not expected:
        raise ValueError("Не удалось определить структуру статьи")
    if resume:
        page.wait_for_timeout(1200)
        title, body = editors(page, url, name)
    current = paragraphs(title)
    if empty_body(body):
        if any(current) and not resume:
            raise DraftContentMismatch("Редактор уже содержит заголовок")
        if not any(current):
            click_field(page, url, 0, name)
            page.keyboard.insert_text(article.title)
            expect(title).not_to_have_text("",timeout=10000)
            page.wait_for_timeout(600)
        accepted = title_state(title,article.title)
        paste_body(page,url,name,article,expected,accepted)
    elif not resume or current != [article.title] or not content_matches(body,expected):
        raise DraftContentMismatch("Содержимое черновика требует сверки")
    expect(page.get_by_text(re.compile(r"^Сохранено(?:\s|$)")).filter(visible=True).first).to_be_visible(timeout=45000)
    page.wait_for_timeout(3000)
    page.reload(wait_until="domcontentloaded")
    title,body=editors(page,url,name)
    page.wait_for_timeout(1000)
    if not content_matches(body,expected):
        if empty_body(body):
            raise ValueError("После обновления текст пуст. Повтор возможен в этом же черновике.")
        raise DraftContentMismatch("После перезагрузки текст или форматирование изменились")
    saved = title_state(title,article.title)
    if saved != article.title:
        raise DraftContentMismatch(f"Текст и форматирование сохранены. Проверьте заголовок ({len(saved)} из {len(article.title)} знаков). Полный заголовок — {article.title}")
