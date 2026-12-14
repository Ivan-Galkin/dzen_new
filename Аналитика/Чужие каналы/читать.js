// Текст статьи Дзена для команды «прочитай канал» (с 14.12.2026).
// Окружение сессии dzen_new (dzen.ru, sso.dzen.ru, sso.passport.yandex.ru, login.vk.com): вход идёт через скрипты, curl не проходит, нужен Chromium.
// Запуск: node "Аналитика/Чужие каналы/читать.js" <папка-вне-репозитория> <ссылка> [<ссылка> ...]
// Пишет в папку <id>.txt (заголовок, просмотры, дочитывания, текст по абзацам) и печатает сводку. Тексты в репозиторий не класть.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [out, ...urls] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36', locale: 'ru-RU' });
  for (const u of urls) {
    const p = await ctx.newPage();
    try {
      await p.goto(u, { waitUntil: 'domcontentloaded', timeout: 60000 });
      let h = '';
      for (let i = 0; i < 25; i++) { h = await p.content(); if (h.includes('"contentState"')) break; await p.waitForTimeout(1000); }
      const m = h.match(/"contentState":"((?:[^"\\]|\\.)*)"/);
      if (!m) { console.log('НЕТ ТЕКСТА', u); continue; }
      const cs = JSON.parse(JSON.parse('"' + m[1] + '"'));
      const blocks = (cs.draftJsState || cs).blocks || [];
      const text = blocks.filter(x => x.type !== 'atomic' && x.text && x.text.trim()).map(x => x.text.trim());
      const num = k => ((h.match(new RegExp('"' + k + '":(\\d+)')) || [])[1] || '');
      const title = ((h.match(/<title>([^<]*)<\/title>/) || [])[1] || '').replace(/ \| Дзен$/, '');
      const id = u.split('/a/')[1].split(/[?#/]/)[0];
      const views = num('views'), vte = num('viewsTillEnd');
      const chars = text.join('').length;
      fs.writeFileSync(path.join(out, id + '.txt'), [title, `просмотры ${views}; дочитывания ${vte}; знаков ${chars}; абзацев ${text.length}`, '', ...text].join('\n\n'));
      console.log([id, views, vte, chars, text.length, title.slice(0, 90)].join(' | '));
    } catch (e) { console.log('ОШИБКА', u, String(e).slice(0, 120)); }
    await p.close();
  }
  await b.close();
})();
