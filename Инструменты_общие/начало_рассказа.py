"""Начало рассказа с реплики не чаще одного рассказа из трёх (с 10.12.2026, решение владельца).

Считаются этот рассказ и два прошлых по номеру в той же папке (главы и рецепты не в счёт).
Проверка действует с номера FROM канала, чтобы не ругать старые рассказы при правке судьи.
"""
import glob
import os
import re

DASH = ('—', '–')


def _num(fn):
    m = re.match(r'Рассказ-0*(\d+)(?:_ГОТОВО-К-ВСТАВКЕ)?\.md$', os.path.basename(fn))
    return int(m.group(1)) if m else None


def _first(path):
    try:
        x = open(path, encoding='utf-8').read()
    except OSError:
        return ''
    if 'Что понадобится' in x:
        return None  # рецепт
    x = re.sub(r'\*\*\[.*?\]\*\*', '', x)
    x = re.sub(r'```.*?```', '', x, flags=re.S).replace('Подпись: Изображение создано ИИ', '')
    ls = [l.strip() for l in x.split('\n') if l.strip()]
    return ls[1] if len(ls) > 1 else ''


def проверить(check, path, first_para, start):
    n = _num(path)
    if n is None or n < start:
        return
    folder = os.path.dirname(os.path.abspath(path))
    files = {}
    for f in glob.glob(os.path.join(folder, 'Рассказ-*.md')):
        k = _num(f)
        if k is not None and k < n:
            files.setdefault(k, f)
    prev = []
    for k in sorted(files, reverse=True):
        fp = _first(files[k])
        if fp is None:
            continue
        prev.append(fp.startswith(DASH))
        if len(prev) == 2:
            break
    cur = first_para.startswith(DASH)
    total = sum(prev) + int(cur)
    check(not cur or total <= 1, 'Начало с реплики, из трёх последних', total,
          'не больше одного (с 10.12.2026): начать картиной, действием, предметом; крючок и подлость всё равно в первых абзацах')
