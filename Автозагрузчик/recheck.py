"""Read existing editors only. Never create, edit or publish an article."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys

from playwright.sync_api import sync_playwright
from main import lock, save
from parser import parse
from pilot import editors, paragraphs
from repository import snapshot
from rich_text import difference, expected_signature
from scanner import scan
from storage import Journal
from studio import EDIT, Studio


def inspect_draft(studio, row, article):
    url = row["draft_url"]
    if not url or not EDIT.fullmatch(url):
        return "Нет корректного адреса"
    if row["digest"] != article.digest:
        return "Исходник изменился после загрузки"
    studio.page.goto(url, wait_until="domcontentloaded", timeout=30000)
    studio.check_editor(url)
    studio.page.wait_for_timeout(1500)
    title, body = editors(studio.page, url, studio.name)
    expected = expected_signature(body, article)
    if not expected:
        return "Не распознана структура исходника"
    result = difference(body, expected)
    if paragraphs(title) != [article.title]:
        return "Заголовок отличается. " + (result or "Основной текст и оформление совпали")
    return result


def check(state, root, targets, journal, context, report):
    channels = json.loads(Path(__file__).with_name("config.example.json").read_text(encoding="utf-8-sig"))["channels"]
    matched = 0
    for channel in channels:
        cid = channel["id"]
        if cid not in targets:
            continue
        items = {i.number:i for i in scan(root, channel)}
        studio = Studio(context, channel, state)
        for number in targets[cid]:
            row = journal.row(cid, number)
            prefix = f"{channel['name']} № {number}"
            try:
                if not row or row["status"] not in ("draft_review", "verified"):
                    result = "Нет записи для сверки"
                else:
                    article = parse(items[number].path.read_text(encoding="utf-8-sig"), keep_prompts=True)
                    result = inspect_draft(studio, row, article)
                    if not result:
                        matched += 1
                        result = "Совпали заголовок, текст и оформление"
                        if row["status"] == "draft_review":
                            with journal.db:
                                journal.db.execute("""UPDATE publications SET status='verified', error=NULL
                                    WHERE channel=? AND number=? AND status='draft_review'
                                    AND draft_url=? AND digest=?""", (cid,number,row["draft_url"],article.digest))
            except Exception as exc:
                result = f"Сверка не завершена. {str(exc)[:240]}"
            line = f"{prefix} — {result}"
            print(line, flush=True)
            report.append(line)
            save(state/"recheck-report.txt", "\n".join(report))
        studio.page.close()
    report.insert(0, f"Совпали с учётом нормализации пробелов и пустых строк — {matched} из {sum(map(len, targets.values()))}. В Дзене ничего не изменено.")
    save(state/"recheck-report.txt", "\n".join(report))
    print(report[0])


def main():
    state = Path(os.environ["LOCALAPPDATA"]) / "DzenDraftLoader"
    targets = {}
    for arg in sys.argv[1:]:
        cid, numbers = arg.split("=")
        targets[cid] = numbers.split(",")
    if not targets or not (state/"publications.sqlite").is_file():
        raise ValueError("Нет списка материалов или локального журнала")
    defaults = json.loads(Path(__file__).with_name("config.example.json").read_text(encoding="utf-8-sig"))
    folders = {c["folder"] for c in defaults["channels"] if c["id"] in targets and c["profile"]=="main"}
    if len(folders) != len(targets):
        raise ValueError("Проверьте каналы профиля main")
    journal = Journal(state/"publications.sqlite")
    with closing(journal.db), lock(state), TemporaryDirectory() as tmp:
        root = Path(tmp)
        revision = snapshot(state, root, folders)
        with sync_playwright() as pw:
            ctx = pw.chromium.launch_persistent_context(str(state/"profiles"/"main"), headless=False, locale="ru-RU")
            try:
                check(state, root, targets, journal, ctx, ["Снимок " + revision])
            finally:
                ctx.close()


if __name__ == "__main__":
    main()
