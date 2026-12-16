"""Windows: validate destinations, read pending cards and arm GitHub timers."""
import base64
import hashlib
import io
import json
import re
import subprocess
import time
import uuid
from datetime import datetime
from PIL import Image
import poster as p
import destinations as routes_api
from setup_pilot import cli, REPO
from queue_cloud import CHANNELS, key, unpack

ROUTES = p.DATA / "channels.json"
FLOW = "dzen-queue.yml"


def configure():
    data = routes_api.defaults()
    if ROUTES.exists():
        saved = json.loads(ROUTES.read_text(encoding="utf8"))
        for code in data:
            if code in saved:
                data[code].update(saved[code])
                if code in routes_api.TELEGRAM and data[code].get("telegram") == routes_api.AUTO:
                    data[code]["telegram"] = routes_api.TELEGRAM[code]
    if not (p.DATA / "edit-channels").exists():
        return data
    p.print("Привязка каналов. Enter оставляет прежнее значение, минус отключает площадку.")
    for code,(name,_,_) in CHANNELS.items():
        row = data.setdefault(code,{})
        for service, hint in [("telegram","@имя или t.me"), ("max","адрес web.max.ru с числом")]:
            while True:
                raw = input(f"{name} / {service} ({hint}) [{row.get(service,'—')}]: ").strip()
                if raw == "-":
                    row[service]=""
                elif raw:
                    if service=="telegram":
                        match = re.fullmatch(r"(?:(?:https?://)?t\.me/|@)?([A-Za-z][A-Za-z_0-9]{3,})/?",raw)
                        if match:
                            row[service]="@"+match[1]
                        elif code=="aigul":
                            try:
                                row[service]=routes_api.tg_id(raw)
                            except p.Problem as exc:
                                p.print(str(exc))
                                continue
                        else:
                            p.print("Укажите публичное имя или числовой ID канала Telegram.")
                            continue
                    else:
                        try:
                            row[service]=str(p.max_id(raw))
                        except p.Problem as exc:
                            p.print(exc)
                            continue
                break
    ROUTES.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    (p.DATA/"edit-channels").unlink(missing_ok=True)
    return data


def resolve(routes):
    api = p.build_opener(p.NoRedirect())
    result, bots, owners = {}, {}, {}
    confirmed = p.DATA / "approved.json"
    old = json.loads(confirmed.read_text()) if confirmed.exists() else {}
    for service in ("telegram","max"):
        if not any(row.get(service) for row in routes.values()):
            continue
        try:
            token, bot = p.secret(api,service)
            bots[service] = bot["id" if service=="telegram" else "user_id"]
        except Exception as exc:
            p.print(service,p.error(exc))
            continue
        found = None
        for code, row in routes.items():
            if code not in CHANNELS or not row.get(service):
                continue
            name = CHANNELS[code][0]
            tag=code+"-"+service
            raw = row[service]
            try:
                if raw == routes_api.AUTO:
                    if old.get(tag) and not (p.DATA/"rebind").exists():
                        raw=old[tag]
                    else:
                        if found is None:
                            try:
                                found=routes_api.discover(api,service,token)
                            except Exception as exc:
                                p.print(service,"— события недоступны",p.error(exc))
                                found={}
                        raw=routes_api.choose(service,code,found)
                        if not raw:
                            p.print(name,service,"пропущен")
                            continue
                if service=="telegram":
                    chat = p.request(api,"https://api.telegram.org/bot"+token+"/getChat",params={"chat_id":raw})
                    chat=chat["result"]
                    dest=str(chat["id"])
                else:
                    dest=str(p.max_id(raw))
                    chat=p.request(api,p.MAX+"/chats/"+dest,headers={"Authorization":token})
                if chat.get("type")!="channel":
                    raise p.Problem("Адрес не является каналом")
                if code=="svoi" and ((service=="max" and dest!="-82368512037438") or
                        (service=="telegram" and chat.get("username")!="dzen_svoi_i_chuzhie")):
                    raise p.Problem("Адрес отличается от проверенного для Свои и чужие")
                public = code in (routes_api.TELEGRAM if service=="telegram" else routes_api.MAX_PUBLIC)
                by_title = routes_api.title_only(service,code,chat)
                if public and not by_title and not routes_api.matches(service,code,chat):
                    raise p.Problem("Публичный адрес отличается от заданного владельцем")
                if not public and not routes_api.matches(service,code,chat):
                    raise p.Problem("Проверьте название и тип частного канала — ожидалось «"+name+"»")
                if old.get(tag) and old[tag]!=dest and not (p.DATA/"rebind").exists():
                    raise p.Problem("Сменился ID. Перепроверьте привязку через Настроить_каналы.bat")
                p.connect(api,service,credentials=(token,bot),destination=dest)
                p.print(name, "→",service,chat.get("title"),dest)
                if (not public or by_title) and old.get(tag)!=dest:
                    if by_title:
                        p.print("MAX не вернул публичный адрес. Сверьте название и ID с web.max.ru.")
                    if input("1 — подтвердить эту пару, Enter — пропустить: ").strip()!="1":
                        continue
                owners.setdefault((service,dest),[]).append(code)
                result.setdefault(code,{})[service]=dest
                old[tag]=dest
            except Exception as exc:
                p.print("Пропуск", name,service,p.error(exc))
    for (service,dest), codes in owners.items():
        if len(codes)>1:
            p.print("Один адрес указан дважды, отключаю обе привязки:",service,codes)
            for code in codes:
                result[code].pop(service)
                old.pop(code+"-"+service,None)
    confirmed.write_text(json.dumps(old))
    (p.DATA/"rebind").unlink(missing_ok=True)
    return result,bots


def pack(code, url, job, dest, bots):
    due,title,texts,photo=job
    env=key(code,url)
    body=dict(channel=code,url=url,at=int(due.timestamp()),to=dest,
              bots={s:bots[s] for s in dest},**{s:texts[s] for s in dest})
    with Image.open(io.BytesIO(photo)) as cover:
        img=cover.convert("RGB")
        for width in (1440,1200,960,768,640):
            img.thumbnail((width,width),Image.Resampling.LANCZOS)
            for quality in (92,86,80,74,68):
                buf=io.BytesIO()
                img.save(buf,"JPEG",quality=quality,optimize=True)
                body["photo"]=base64.b64encode(buf.getvalue()).decode()
                data=base64.b64encode(json.dumps(body,ensure_ascii=False).encode()).decode()
                if len(data)<=8*47000:
                    unpack(data,env)
                    p.print("Обложка к отправке",img.size,"JPEG",quality)
                    return data
    raise p.Problem("Обложка слишком велика")


def cli_reason(stderr, status):
    # stderr can include payloads or URLs. Only expose fixed categories.
    match = re.search(rb"HTTP[ /]+(\d{3})", stderr, re.I)
    if match:
        return "HTTP " + match[1].decode()
    for pattern, label in [
        (rb"rate limit|too many requests", "ограничение запросов"),
        (rb"timeout|timed out|deadline exceeded", "тайм-аут"),
        (rb"EOF|connection reset|connection closed|broken pipe", "обрыв связи"),
        (rb"certificate|TLS", "соединение TLS"),
        (rb"no such host|could not resolve", "ошибка DNS"),
        (rb"auth login|unauthorized|authentication", "проверьте вход в GitHub"),
        (rb"too large|too long|size limit", "превышен размер"),
    ]:
        if re.search(pattern, stderr, re.I):
            return label
    return f"код выхода {status}"


def chunks(data):
    parts = [data[i:i+47000] for i in range(0,len(data),47000)]
    if not 1 <= len(parts) <= 8:
        raise p.Problem("Размер задания вне допустимого диапазона")
    parts[0] = f"v2:{len(parts)}:{hashlib.sha256(data.encode()).hexdigest()}:" + parts[0]
    return parts


def unfinished(env):
    return p.DATA / (env + ".uploading")


class Hub:
    def __init__(self):
        self.gh=cli()

    def call(self,*args,data=None):
        res=subprocess.run([self.gh,*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        if res.returncode:
            reason=cli_reason(res.stderr,res.returncode)
            raise p.Problem(f"GitHub {args[0]} {args[1]} — {reason}")
        return res.stdout

    def api(self,route,*args):
        value=self.call("api","repos/"+REPO+"/"+route,*args)
        return json.loads(value) if value.strip() else {}

    def upload_parts(self, env, data):
        parts = chunks(data)
        # Write the header last. Retrying the same secret does not send a post.
        for index in reversed(range(len(parts))):
            name = "DZEN_ARTICLE" + (f"_{index}" if index else "")
            for attempt in range(4):
                try:
                    self.call("secret","set",name,"--repo",REPO,"--env",env,data=parts[index].encode())
                    break
                except (p.Problem,subprocess.TimeoutExpired,OSError) as exc:
                    reason=p.error(exc)
                    if attempt == 3 or any(x in reason for x in ("HTTP 401","HTTP 404","HTTP 422","превышен размер")):
                        raise p.Problem(f"часть {index+1}/{len(parts)} — {reason}") from None
                    delay=(2,6,15)[attempt]
                    p.print(f"Часть {index+1}/{len(parts)} — {reason}. Повтор через {delay} с.")
                    time.sleep(delay)

    def queue(self,jobs,skipped=()):
        batch=uuid.uuid4().hex[:16]
        timers={}
        for env,(at,data,title) in jobs.items():
            minutes=int((at-time.time())//60)
            if not 1<=minutes<=43200:
                p.print("Пропуск — до выхода меньше минуты или больше 30 дней:",title)
                continue
            try:
                if (p.DATA/env).exists():
                    raise p.Problem("Уже зарезервировано")
                unfinished(env).touch()
                info=self.api("environments/"+env,"-X","PUT","-F",f"wait_timer={minutes}")
                if not any(rule.get("wait_timer")==minutes for rule in info.get("protection_rules",[])):
                    raise p.Problem("Таймер не создан")
                self.upload_parts(env,data)
                timers[env]=minutes
            except Exception as exc:
                p.print("Не запланировано",title,p.error(exc))
        if not timers:
            raise p.Problem("Нет новых таймеров")
        # Reserve before dispatch. Never automatically resend an ambiguous batch.
        for env in timers:
            (p.DATA/env).write_text(batch)
            unfinished(env).unlink(missing_ok=True)
        route="actions/workflows/"+FLOW
        self.api(route+"/dispatches","-f","ref=master","-f","inputs[batch]="+batch,
                 "-f","inputs[keys]="+json.dumps(list(timers)))
        p.print("Группа",batch,"— ожидаю подтверждение",len(timers),"таймеров")
        base=None
        for _ in range(45):
            time.sleep(4)
            if not base:
                runs=self.api(route+"/runs?event=workflow_dispatch&per_page=30")["workflow_runs"]
                run=next((r for r in runs if r["display_title"]=="Dzen queue "+batch),None)
                if not run:
                    continue
                p.print(run["html_url"])
                base="actions/runs/"+str(run["id"])
            if self.api(base)["status"]=="completed":
                raise p.Problem("Запуск завершён. Проверьте результат по ссылке.")
            waiting=self.api(base+"/pending_deployments")
            seen={x["environment"]["name"]:x["wait_timer"] for x in waiting if x.get("wait_timer_started_at")}
            if timers==seen:
                p.print("GitHub подтвердил таймеры:",len(seen),"из",len(jobs),"подготовленных.")
                if skipped or len(seen)!=len(jobs):
                    for env,(_,_,title) in jobs.items():
                        if env not in timers:
                            p.print("Без таймера:",title)
                    raise p.Problem("Часть публикаций пропущена. Подтверждённые таймеры активны. Повторите запуск до выхода пропущенных статей.")
                p.print("ПК можно выключить.")
                return
        raise p.Problem("Не все таймеры подтверждены. Проверьте Actions, не запускайте повторно.")


def prepare():
    from playwright.sync_api import sync_playwright
    routes=configure()
    destinations,bots=resolve(routes)
    p.print("Подключено площадок:",sum(map(len,destinations.values())),"из 14")
    if not any(destinations.values()):
        raise p.Problem("Нет проверенных каналов. Проверьте права ботов.")
    if sum(map(len,destinations.values())) < 14:
        p.print("При частичном запуске пропущенные площадки не получат эти статьи при повторе.")
        if input("1 — продолжить с подключёнными, Enter — остановить до постановки: ").strip()!="1":
            raise p.Problem("Новые таймеры не запускались.")
    hub=Hub()
    # Also check existing environments when using a different PC.
    known=set()
    page_no=1
    while True:
        entries=hub.api(f"environments?per_page=100&page={page_no}")["environments"]
        known.update(e["name"] for e in entries)
        if len(entries)<100:
            break
        page_no+=1
    jobs={}
    skipped=[]
    with sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(str(p.HOME/"profiles"/"main"),headless=False,timezone_id="Europe/Moscow")
        try:
            for code,channel in CHANNELS.items():
                dest=destinations.get(code)
                if not dest:
                    skipped.append(channel[0]+" — нет подключённых площадок")
                    continue
                previous=list(ctx.pages)
                try:
                    p.print("Проверяю",channel[0])
                    subprocess.run(["git","-C",str(p.ROOT),"checkout","-q","FETCH_HEAD","--",channel[1]],check=True)
                    items=p.collect(ctx,False,channel,skipped)
                    for url,item in items.items():
                        env=key(code,url)
                        if (p.DATA/env).exists():
                            p.print("Уже учтено",item[1],(p.DATA/env).read_text())
                            continue
                        if env in known and not unfinished(env).exists():
                            skipped.append(item[1]+" — статус окружения неизвестен")
                            p.print("Есть окружение GitHub, проверьте статус перед повтором",env,item[1])
                            continue
                        try:
                            data=pack(code,url,item,dest,bots)
                        except Exception as exc:
                            skipped.append(item[1]+" — "+p.error(exc))
                            continue
                        p.print(channel[0],item[0].strftime("%d.%m %H:%M МСК"),item[1],list(dest))
                        jobs[env]=(item[0].timestamp(),data,item[1])
                except Exception as exc:
                    skipped.append(channel[0]+" — "+p.error(exc))
                finally:
                    for page in ctx.pages:
                        if page not in previous:
                            page.close()
        finally:
            ctx.close()
    for problem in skipped:
        p.print("Проверьте:",problem)
    if jobs:
        hub.queue(jobs,skipped)
    elif skipped:
        raise p.Problem("Есть пропуски. Новых заданий не создано.")
    else:
        p.print("Новых заданий не создано.")
