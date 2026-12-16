#!/usr/bin/env python3
"""Вычитка рассказа вторым проверяющим (GPT через OpenAI API).

Запуск из корня репозитория:
  python3 Аналитика/Вычитка/gpt_vychitka.py <файл рассказа> [модели через запятую] [файл задания]

По умолчанию модель gpt-6.2-sol, рассуждения high, задание задание_gpt.txt
(задание владельца, по которому GPT-6.2 делает аудиты в ChatGPT).
Несколько моделей («gpt-6.2-sol,gpt-6.2-astra») идут одновременно, ответы печатаются подряд.
Ключ подставляет прокси окружения, в коде его нет.
"""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = (sys.argv[2] if len(sys.argv) > 2 else 'gpt-6.2-sol').split(',')
TASK = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'задание_gpt.txt')


def clean(t):
    """Убирает промты картинок, подписи и концовку с призывом подписаться."""
    t = re.sub(r'\*\*\[ФОТО.*?\]\*\*\n```.*?```\n(Подпись:[^\n]*\n)?', '', t, flags=re.S)
    t = t.split('**Спасибо, что дочитали')[0]
    return re.sub(r'\n{3,}', '\n\n', t).strip()


def ask(model, instr, text):
    body = {'model': model, 'instructions': instr, 'input': text,
            'reasoning': {'effort': 'high'}}
    req = urllib.request.Request('https://api.openai.com/v1/responses',
                                 data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json',
                                          'Authorization': 'Bearer proxy-injected'})
    d = json.load(urllib.request.urlopen(req, timeout=900))
    out = [c.get('text', '') for o in d.get('output', []) if o.get('type') == 'message'
           for c in o.get('content', []) if c.get('type') == 'output_text']
    u = d.get('usage', {})
    return model, '\n'.join(out).strip(), u.get('input_tokens'), u.get('output_tokens')


def main():
    text = clean(open(sys.argv[1], encoding='utf-8').read())
    instr = open(TASK, encoding='utf-8').read()
    with ThreadPoolExecutor(len(MODELS)) as ex:
        res = list(ex.map(lambda m: ask(m, instr, text), MODELS))
    for model, out, ti, to in res:
        if len(res) > 1:
            print(f'===== {model} =====')
        print(out + '\n')
        print(f'[модель {model}; токены: вход {ti}, выход {to}]', file=sys.stderr)


if __name__ == '__main__':
    main()
